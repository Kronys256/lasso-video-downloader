"""Fermeture d'un navigateur qui verrouille ses cookies (Windows).

Sous Windows, les navigateurs dérivés de Chromium gardent leur base de cookies pour eux tant
qu'un de leurs processus tourne, même sans fenêtre (icône près de l'horloge, applications en
arrière-plan). On ferme d'abord les fenêtres comme le ferait l'utilisateur, ce qui laisse au
navigateur le temps d'enregistrer sa session et de demander confirmation si besoin. Les
processus restants ne sont arrêtés d'office qu'une fois toutes les fenêtres fermées.
"""
import ctypes
import os
import time

IS_WINDOWS = os.name == "nt"

# Réglage cookies_browser -> (exécutable, morceau du chemin exigé, morceau du chemin exclu).
# Le chemin distingue Chrome de Chromium (chrome.exe tous les deux) et Opera d'Opera GX.
_EXES = {
    "chrome": ("chrome.exe", "\\google\\chrome", None),
    "chromium": ("chrome.exe", "\\chromium\\", None),
    "edge": ("msedge.exe", None, None),
    "brave": ("brave.exe", None, None),
    "opera": ("opera.exe", None, "opera gx"),
    "operagx": ("opera.exe", "opera gx", None),
    "vivaldi": ("vivaldi.exe", None, None),
}

CLOSED = "closed"            # plus aucun processus
WINDOW_OPEN = "window_open"  # une fenêtre reste ouverte : le navigateur attend une réponse
FAILED = "failed"            # processus impossible à arrêter
UNSUPPORTED = "unsupported"


def can_close(browser):
    return IS_WINDOWS and browser in _EXES


def _matches(browser, path):
    exe, need, exclude = _EXES[browser]
    path = path.lower()
    return (path.rsplit("\\", 1)[-1] == exe and (need is None or need in path)
            and (exclude is None or exclude not in path))


def _kernel32():
    from ctypes import wintypes
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k.OpenProcess.restype = wintypes.HANDLE
    k.CloseHandle.argtypes = [wintypes.HANDLE]
    k.TerminateProcess.argtypes = [wintypes.HANDLE, wintypes.UINT]
    k.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    k.K32EnumProcesses.argtypes = [
        ctypes.POINTER(wintypes.DWORD), wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
    return k


def _process_path(k, pid):
    from ctypes import wintypes
    handle = k.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return ""   # processus d'un autre utilisateur, ou déjà fini
    try:
        buf = ctypes.create_unicode_buffer(32768)
        size = wintypes.DWORD(len(buf))
        return buf.value if k.QueryFullProcessImageNameW(handle, 0, buf, ctypes.byref(size)) else ""
    finally:
        k.CloseHandle(handle)


def _pids(k, match):
    from ctypes import wintypes
    array = (wintypes.DWORD * 16384)()
    used = wintypes.DWORD()
    if not k.K32EnumProcesses(array, ctypes.sizeof(array), ctypes.byref(used)):
        return set()
    count = used.value // ctypes.sizeof(wintypes.DWORD)
    return {pid for pid in array[:count] if pid and match(_process_path(k, pid))}


def _windows(pids):
    """Fenêtres visibles de premier niveau de ces processus, boîtes de dialogue comprises."""
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(hwnd, _lparam):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(owner))
        if owner.value in pids and user32.IsWindowVisible(wintypes.HWND(hwnd)):
            found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    return found


def _wait(condition, timeout):
    end = time.time() + timeout
    while time.time() < end:
        if condition():
            return True
        time.sleep(0.2)
    return condition()


def close(browser, timeout=10.0):
    """Ferme le navigateur ; renvoie CLOSED, WINDOW_OPEN, FAILED ou UNSUPPORTED."""
    if not can_close(browser):
        return UNSUPPORTED
    return _close(lambda path: _matches(browser, path), timeout)


def _close(match, timeout):
    from ctypes import wintypes
    k = _kernel32()
    pids = _pids(k, match)
    if not pids:
        return CLOSED
    user32 = ctypes.windll.user32
    for hwnd in _windows(pids):
        # GW_OWNER : une boîte de dialogue suit la fenêtre qui la possède
        if not user32.GetWindow(wintypes.HWND(hwnd), 4):
            user32.PostMessageW(wintypes.HWND(hwnd), 0x0010, 0, 0)   # WM_CLOSE
    # Fenêtre encore là : page qui demande « Quitter le site ? », téléchargement en cours...
    # C'est à l'utilisateur de répondre, rien n'est arrêté de force.
    if not _wait(lambda: not _windows(_pids(k, match)), timeout):
        return WINDOW_OPEN
    # Laisse le navigateur finir d'écrire son profil avant d'arrêter ce qui reste
    if _wait(lambda: not _pids(k, match), 4.0):
        return CLOSED
    for pid in _pids(k, match):
        handle = k.OpenProcess(0x0001, False, pid)   # PROCESS_TERMINATE
        if handle:
            k.TerminateProcess(handle, 1)
            k.CloseHandle(handle)
    return CLOSED if _wait(lambda: not _pids(k, match), 3.0) else FAILED
