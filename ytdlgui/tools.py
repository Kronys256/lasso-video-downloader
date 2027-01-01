"""Versions de yt-dlp, ffmpeg et Deno : celles de la machine et les dernières publiées.

- yt-dlp et Deno : numéro de la dernière release GitHub ;
- ffmpeg : dernière version stable proposée par BtbN (d'où Lasso le télécharge). Ses builds de
  développement (« N-123456-g…-20270101 ») sont refaits chaque jour : ils ne sont jugés
  dépassés qu'après FFMPEG_MASTER_DAYS.
"""
import datetime
import re
import subprocess
import urllib.request

from .binaries import CREATE_NO_WINDOW, FFMPEG_RELEASE_URL

FFMPEG_MASTER_DAYS = 90
_LATEST_PAGE = {"ytdlp": "https://github.com/yt-dlp/yt-dlp/releases/latest",
                "deno": "https://github.com/denoland/deno/releases/latest"}
# Liste des fichiers de la release, en HTML : l'API de GitHub, limitée à 60 demandes par heure
# et par adresse, sert déjà aux mises à jour de Lasso
_FFMPEG_FILES = "https://github.com/BtbN/FFmpeg-Builds/releases/expanded_assets/latest"


def _open(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Lasso"}), timeout=20)


# ------------------------------------------------------------------ dernières versions
def latest():
    """{"ytdlp": "2026.12.12", "deno": "2.9.10", "ffmpeg": "9.1"} ; sans celles qui n'ont pas
    pu être lues."""
    found = {}
    for tool, page in _LATEST_PAGE.items():
        try:
            with _open(page) as resp:   # redirige vers .../releases/tag/<version>
                tag = resp.geturl().rsplit("/", 1)[-1].lstrip("v")
        except OSError:
            continue
        if numbers(tag):
            found[tool] = tag
    try:
        with _open(_FFMPEG_FILES) as resp:
            page = resp.read().decode("utf-8", "replace")
        stable = {v for v in re.findall(r"ffmpeg-n(\d+\.\d+)-latest-", page)
                  if "/" + ffmpeg_url(v).rsplit("/", 1)[-1] in page}
        if stable:
            found["ffmpeg"] = max(stable, key=numbers)
    except OSError:
        pass
    return found


def ffmpeg_url(version):
    """Archive BtbN d'une version stable (ffmpeg-n9.1-latest-win64-gpl-9.1.zip)."""
    url = FFMPEG_RELEASE_URL.replace("-master-latest-", "-n%s-latest-" % version)
    return url.replace("-gpl.", "-gpl-%s." % version)


# ------------------------------------------------------------------ versions installées
def installed(tool, path):
    """Version de l'exécutable, telle qu'affichée dans la barre latérale ; "" si illisible."""
    try:
        out = subprocess.run([path, "-version" if tool == "ffmpeg" else "--version"], capture_output=True,
                             text=True, timeout=30, encoding="utf-8", errors="replace",
                             stdin=subprocess.DEVNULL, creationflags=CREATE_NO_WINDOW).stdout
    except (OSError, subprocess.SubprocessError):
        return ""
    return read_version(tool, out)


def read_version(tool, out):
    line = (out.strip().splitlines() or [""])[0]
    if tool == "ytdlp":
        return line.strip()
    if tool == "deno":
        m = re.match(r"deno (\d+\.\d+\.\d+)", line)
        return m.group(1) if m else ""
    m = re.match(r"ffmpeg version n?(\d+(?:\.\d+)+)", line)
    if m:
        return m.group(1)
    m = re.match(r"ffmpeg version N-\S*?(\d{4})(\d\d)(\d\d)\b", line)   # build de développement daté
    return "-".join(m.groups()) if m else ""


def numbers(version):
    """"2026.12.12" -> (2026, 12, 12) ; () si ce n'est pas un numéro de version."""
    m = re.match(r"\d+(?:\.\d+)+", str(version or ""))
    return tuple(int(n) for n in m.group(0).split(".")) if m else ()


def outdated(tool, version, last, today=None):
    """La version installée est-elle dépassée par `last` ? Dans le doute, non."""
    if not version or not last:
        return False
    if tool == "ffmpeg" and re.fullmatch(r"\d{4}-\d\d-\d\d", version):
        built = datetime.date.fromisoformat(version)
        return ((today or datetime.date.today()) - built).days > FFMPEG_MASTER_DAYS
    a, b = numbers(version), numbers(last)
    return bool(a and b and a < b)
