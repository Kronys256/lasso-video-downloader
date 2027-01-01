"""Liaison avec l'extension de navigateur (dossier extension/) : reçoit d'elle le lien d'une
page et les cookies de son site, que le navigateur ouvert garde sous verrou.

Petit serveur HTTP sur 127.0.0.1, ouvert seulement si le réglage extension_on est actif :
- une page web ne peut pas s'en servir : l'en-tête Origin, que le navigateur impose, doit être
  celui d'une extension ;
- une extension doit être autorisée une fois dans Lasso. Elle choisit un jeton secret, et
  l'utilisateur vérifie que le code affiché est le même des deux côtés ;
- avant d'envoyer des cookies, l'extension vérifie qu'elle parle bien à Lasso : il doit
  prouver qu'il connaît le jeton (HMAC d'un nombre aléatoire), sans jamais le renvoyer.
"""
import hashlib
import hmac
import http.server
import json
import re
import socket
import threading
import time

PORTS = (47653, 47654, 47655)   # les mêmes que dans extension/background.js
MAX_BODY = 2 * 1024 * 1024
MAX_CLIENTS = 10
PAIR_TIMEOUT = 120   # secondes pendant lesquelles une demande d'autorisation reste valable

_ORIGIN = re.compile(r"chrome-extension://[a-p]{32}")
_CLIENT = re.compile(r"[0-9a-f]{16,64}")
_TOKEN = re.compile(r"[0-9a-f]{64}")
_CODE = re.compile(r"\d{4}")


def _match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def proof(token, nonce):
    return hmac.new(token.encode(), ("lasso:" + nonce).encode(), hashlib.sha256).hexdigest()


def netscape(cookies):
    """Contenu d'un fichier cookies.txt à partir des cookies de chrome.cookies.getAll()."""
    lines = ["# Netscape HTTP Cookie File"]
    for c in cookies if isinstance(cookies, list) else []:
        if not isinstance(c, dict):
            continue
        domain, name, value = (c.get(k) for k in ("domain", "name", "value"))
        path = c.get("path") or "/"
        if not all(isinstance(v, str) for v in (domain, name, value, path)) or not domain or not name:
            continue
        # Une tabulation ou un saut de ligne fabriquerait d'autres champs ou d'autres lignes
        if any(ch in v for v in (domain, name, value, path) for ch in "\t\r\n\0"):
            continue
        host_only = bool(c.get("hostOnly"))
        domain = domain.lstrip(".") if host_only else "." + domain.lstrip(".")
        expires = c.get("expirationDate")
        expires = int(expires) if isinstance(expires, (int, float)) and expires > 0 else 0
        lines.append("\t".join((domain, "FALSE" if host_only else "TRUE", path,
                                "TRUE" if c.get("secure") else "FALSE", str(expires), name, value)))
    return "\n".join(lines) + "\n"


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    # Sous Windows, SO_REUSEADDR laisserait un autre programme écouter sur le même port
    allow_reuse_address = False

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        pass   # connexion coupée par le navigateur


class Bridge:
    """on_pair(client, code) : une extension demande l'autorisation ; on_download(url, cookies,
    start) -> dict : réponse envoyée à l'extension ; on_change() : autorisations à enregistrer."""

    def __init__(self, clients, on_pair, on_download, on_change):
        self._lock = threading.Lock()
        self._clients = {}
        for c in clients if isinstance(clients, list) else []:
            if (isinstance(c, dict) and _match(_CLIENT, c.get("client")) and _match(_TOKEN, c.get("token"))
                    and _match(_ORIGIN, c.get("origin"))):
                self._clients[c["client"]] = {"origin": c["origin"], "token": c["token"]}
        self._pending = None
        self._on_pair, self._on_download, self._on_change = on_pair, on_download, on_change
        self._server = None

    # ---------------------------------------------------------- vie du serveur
    def start(self):
        """Ouvre le premier port libre ; renvoie False si aucun ne l'est."""
        with self._lock:
            if self._server is not None:
                return True
            for port in PORTS:
                try:
                    server = _Server(("127.0.0.1", port), self._handler())
                except OSError:
                    continue
                self._server = server
                threading.Thread(target=server.serve_forever, daemon=True).start()
                return True
        return False

    def stop(self):
        with self._lock:
            server, self._server = self._server, None
            self._pending = None
        if server is not None:
            server.shutdown()
            server.server_close()

    # ---------------------------------------------------------- autorisations
    def clients(self):
        with self._lock:
            return [dict(c, client=cid) for cid, c in self._clients.items()]

    def forget_all(self):
        with self._lock:
            self._clients = {}
        self._on_change()

    def answer(self, client, accept):
        """Réponse de l'utilisateur à une demande d'autorisation."""
        with self._lock:
            p = self._pending
            if p is None or p["client"] != client:
                return False
            self._pending = None
            if not accept:
                return False
            while len(self._clients) >= MAX_CLIENTS:
                del self._clients[next(iter(self._clients))]
            self._clients[client] = {"origin": p["origin"], "token": p["token"]}
        self._on_change()
        return True

    # ---------------------------------------------------------- requêtes
    def _ping(self, origin, headers, data):
        nonce = data.get("nonce")
        if not isinstance(nonce, str) or not 16 <= len(nonce) <= 128:
            return 400, {"error": "bad_request"}
        with self._lock:
            c = self._clients.get(str(data.get("client")))
            p = self._pending
            waiting = (p is not None and p["client"] == data.get("client")
                       and time.time() - p["at"] < PAIR_TIMEOUT)
        if waiting or c is None or c["origin"] != origin:
            return 200, {"app": "lasso", "known": False, "waiting": waiting}
        return 200, {"app": "lasso", "known": True, "proof": proof(c["token"], nonce)}

    def _pair(self, origin, headers, data):
        client, token, code = data.get("client"), data.get("token"), data.get("code")
        if not (_match(_CLIENT, client) and _match(_TOKEN, token) and _match(_CODE, code)):
            return 400, {"error": "bad_request"}
        with self._lock:
            p = self._pending
            if p is not None and time.time() - p["at"] < PAIR_TIMEOUT:
                # Une seule question à la fois : une extension ne peut pas en ouvrir en série
                same = p["client"] == client and p["token"] == token and p["code"] == code
                return (200, {"pending": True}) if same else (429, {"error": "busy"})
            self._pending = {"client": client, "token": token, "code": code, "origin": origin, "at": time.time()}
        self._on_pair(client, code)
        return 200, {"pending": True}

    def _download(self, origin, headers, data):
        with self._lock:
            c = self._clients.get(headers.get("X-Lasso-Client", ""))
        if (c is None or c["origin"] != origin
                or not hmac.compare_digest(c["token"].encode(), headers.get("X-Lasso-Token", "").encode())):
            return 403, {"error": "not_allowed"}
        url = data.get("url")
        if not isinstance(url, str) or len(url) > 8192 or not re.match(r"https?://[^\s]+$", url):
            return 400, {"error": "bad_request"}
        return 200, self._on_download(url, data.get("cookies"), data.get("start") is not False)

    def _handler(self):
        routes = {"/ping": self._ping, "/pair": self._pair, "/download": self._download}

        class Handler(http.server.BaseHTTPRequestHandler):
            timeout = 10
            server_version = "Lasso"
            sys_version = ""

            def log_message(self, *args):
                pass

            def _reply(self, status, data):
                body = json.dumps(data).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")
                self.end_headers()
                self.wfile.write(body)
                self.close_connection = True

            def do_POST(self):
                origin = self.headers.get("Origin", "")
                # Host : bloque un site qui ferait pointer son propre nom vers 127.0.0.1
                if (not _match(_ORIGIN, origin)
                        or self.headers.get("Host") != "127.0.0.1:%d" % self.server.server_address[1]):
                    return self._reply(403, {"error": "not_allowed"})
                route = routes.get(self.path)
                if route is None:
                    return self._reply(404, {"error": "not_found"})
                try:
                    length = int(self.headers.get("Content-Length", ""))
                    if not 0 <= length <= MAX_BODY:
                        return self._reply(413, {"error": "too_large"})
                    data = json.loads(self.rfile.read(length).decode("utf-8"))
                    if not isinstance(data, dict):
                        raise ValueError
                except (ValueError, RecursionError):
                    return self._reply(400, {"error": "bad_request"})
                try:
                    status, answer = route(origin, self.headers, data)
                except Exception:
                    status, answer = 500, {"error": "internal"}
                self._reply(status, answer)

        return Handler
