"""Connexions HTTPS qui ignorent les certificats expirés gardés par Windows.

Windows conserve les certificats intermédiaires déjà rencontrés, même périmés. Python les
charge tous, et OpenSSL les préfère à ceux qu'envoie le serveur : un vieux « ISRG Root X2 »
expiré suffit à faire refuser github.com (« certificate has expired »), dont le certificat est
pourtant valide. Les écarter ne relâche rien : un certificat expiré n'est jamais accepté.
"""
import functools
import os
import ssl
import time
import urllib.request


@functools.lru_cache(maxsize=1)
def context():
    default = ssl.create_default_context()
    if os.name != "nt":
        return default
    now = time.time()
    valid = [der for der, cert in zip(default.get_ca_certs(binary_form=True), default.get_ca_certs())
             if ssl.cert_time_to_seconds(cert["notAfter"]) > now]
    if not valid:
        return default
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)   # vérifie le certificat et le nom du serveur
    ctx.verify_flags = default.verify_flags
    ctx.load_verify_locations(cadata=b"".join(valid))
    return ctx


def install():
    """Pour toutes les requêtes urllib de l'application (mises à jour, installation d'outils)."""
    urllib.request.install_opener(urllib.request.build_opener(urllib.request.HTTPSHandler(context=context())))
