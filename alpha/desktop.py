"""Resolve everyday desktop requests without sending keystrokes to unrelated apps."""

import ctypes as c
import os
import re
import time
import unicodedata
from ctypes import wintypes as w
from dataclasses import dataclass

import psutil

user = c.windll.user32
user.GetForegroundWindow.restype = w.HWND
user.GetWindow.restype = w.HWND

APPS = {
    "chrome": ("chrome.exe", "google chrome", "browser", "navigateur", "chromium"),
    "edge": ("msedge.exe", "microsoft edge"),
    "firefox": ("firefox.exe", "mozilla firefox"),
    "notepad": ("notepad.exe", "bloc notes", "bloc-notes"),
    "explorer": (
        "explorer.exe",
        "file explorer",
        "windows explorer",
        "explorateur de fichiers",
    ),
    "calculator": ("calculatorapp.exe", "calculatrice", "calc"),
    "spotify": ("spotify.exe",),
    "discord": ("discord.exe",),
    "vscode": ("code.exe", "vs code", "visual studio code"),
    "steam": ("steam.exe",),
    "terminal": ("windowsterminal.exe", "windows terminal"),
    "alpha": ("python.exe", "assistant", "yourself"),
    "player": (
        "chrome.exe",
        "youtube",
        "youtube player",
        "music player",
        "alpha player",
        "music",
        "lecteur",
        "session chrome",
        "alpha browser",
        "alpha chrome",
        "music window",
        "youtube music",
        "chrome music",
        "alpha session",
        "session youtube",
        "session chromium",
        "chrome session",
        "browser session",
        "chromium session",
        "youtube session",
        "playwright",
        "playwright session",
    ),
    "current": (
        "",
        "current",
        "active",
        "this",
        "current window",
        "active window",
        "fenetre active",
        "fenetre actuelle",
        "this window",
        "window",
    ),
    "last": ("", "it", "that", "that window", "la", "le", "celle ci", "same window"),
}
ALIASES = {
    alias: name for name, values in APPS.items() for alias in (name, *values[1:])
}
VERBS = {
    "minimize": "minimize|minimise|hide|put away|put in the background|send to the background|reduis|reduire|minimiser|cache|masque",
    "maximize": "maximize|maximise|expand|maximiser|agrandis|agrandir",
    "restore": "restore|unminimize|unminimise|bring back|restore down|show|reopen|restaure|retablis|reaffiche|ramene",
    "focus": "focus on|focus|go back to|switch to|bring up|bring to front|show me|passe sur|va sur|affiche|reviens sur",
    "close": "close|quit|exit|ferme|fermer|close down",
}
LAUNCH = {
    "calculator": "calc.exe",
    "explorer": "explorer.exe",
    "notepad": "notepad.exe",
    "settings": "ms-settings:",
    "paint": "mspaint.exe",
    "task manager": "taskmgr.exe",
    "control panel": "control.exe",
    "snipping tool": "ms-screenclip:",
    "bluetooth settings": "ms-settings:bluetooth",
    "display settings": "ms-settings:display",
    "sound settings": "ms-settings:sound",
    "volume mixer": "ms-settings:apps-volume",
    "downloads": "shell:Downloads",
    "documents": "shell:Personal",
    "desktop": "shell:Desktop",
    "parametres": "ms-settings:",
    "gestionnaire des taches": "taskmgr.exe",
    "telechargements": "shell:Downloads",
}
SITES = {
    "gmail": "mail.google.com",
    "google": "www.google.com",
    "github": "github.com",
    "google maps": "maps.google.com",
    "youtube music": "music.youtube.com",
    "chatgpt": "chatgpt.com",
    "reddit": "www.reddit.com",
    "twitch": "www.twitch.tv",
    "google drive": "drive.google.com",
}


def clean(text):
    s = "".join(
        ch
        for ch in unicodedata.normalize("NFD", text.lower())
        if not unicodedata.combining(ch)
    )
    s = re.sub(r"[,?!.'\u2019\-]+", " ", s)
    s = " ".join(s.split())
    s = re.sub(
        r"^(?:(?:can you|could you|would you|will you|do you mind|please|just|go ahead and|i want you to|i need you to|est ce que|tu peux|peux tu|pourrais tu|vous pouvez|pouvez vous|s il te plait|s il vous plait) )+",
        "",
        s,
    )
    return re.sub(
        r"(?: (?:please|for me|right now|real quick|s il te plait|s il vous plait))+$",
        "",
        s,
    )


def target(s):
    if s in ALIASES:
        return ALIASES[s]
    s = re.sub(
        r"^(?:the |my |this |la |le |les |l |ma |mon |cette |la fenetre de |fenetre de |session de )+",
        "",
        s,
    )
    s = re.sub(r"^(?:fenetre |session )(?:de |du )?", "", s)
    return ALIASES.get(s) or ALIASES.get(
        re.sub(r" (?:window|app|application|session|fenetre)$", "", s)
    )


def volume_intent(s):
    """Keep explicit targets (to 30) distinct from changes (up by 30)."""
    s = re.sub(r"\b(?:a little bit|a little|a bit|slightly|un peu)\b", "", s)
    s = " ".join(s.split())
    amount = re.search(
        r" (?:(by|de|to|at|a|sur) )?(\d{1,3})(?: ?%| percent| pour cent)?$", s
    )
    if amount:
        unit, value = amount[1], int(amount[2])
        if value > 100:
            return None
        s = s[: amount.start()]
    subject = r"(?:(?:the|my|le|la) )?(?:(?:system|windows|master|audio) )?(?:volume|sound|son)(?: level)?"
    obj = rf"(?:{subject}|it)"
    up = r"raise|increase|boost|crank|monte|augmente|augmentez|montez"
    down = r"lower|decrease|reduce|drop|baisse|diminue|reduis|baissez"
    for sign, verbs, directions in (
        (1, up, "up|higher|louder|plus fort"),
        (-1, down, "down|lower|quieter|softer|moins fort"),
    ):
        direction = rf"(?:{directions})"
        prefix = rf"(?:(?:turn|change|adjust|set|move|put|bring|make|mets|{verbs}) )?"
        if (
            re.fullmatch(rf"(?:{verbs}) {obj}", s)
            or re.fullmatch(rf"{prefix}{obj} {direction}", s)
            or re.fullmatch(rf"{prefix}{direction} {subject}", s)
            or re.fullmatch(direction, s)
        ):
            if not amount:
                return "key", "volume up" if sign > 0 else "volume down"
            if unit in ("to", "at", "a", "sur"):
                return "audio", value
            return "audio", ("delta", sign * value)
    if (
        amount
        and unit not in ("by", "de")
        and re.fullmatch(
            rf"(?:(?:set|turn|change|adjust|put|mets|regle) )?{subject}", s
        )
    ):
        return "audio", value
    return None


def intent(text):
    s = clean(text)
    shortcuts = {
        "new tab": "new",
        "open a new tab": "new",
        "open a new chrome tab": "new",
        "open a new tab in chrome": "new",
        "ouvre un nouvel onglet": "new",
        "next tab": "next",
        "switch to the next tab": "next",
        "onglet suivant": "next",
        "previous tab": "previous",
        "switch to the previous tab": "previous",
        "onglet precedent": "previous",
        "refresh the page": "reload",
        "reload the page": "reload",
        "refresh chrome": "reload",
        "refresh this page": "reload",
        "actualise la page": "reload",
        "recharge la page": "reload",
        "go back in chrome": "back",
        "go back a page": "back",
        "page precedente": "back",
        "go forward in chrome": "forward",
        "page suivante": "forward",
        "zoom in on chrome": "in",
        "zoom out on chrome": "out",
        "reset chrome zoom": "reset",
        "reopen the last tab": "reopen",
        "reopen closed tab": "reopen",
        "restore the last tab": "reopen",
    }
    if s in (
        "go fullscreen",
        "make it fullscreen",
        "full screen",
        "plein ecran",
        "put the video in full screen",
        "fullscreen the video",
    ):
        return "player", ("fullscreen", 0)
    if s in ("exit fullscreen", "exit full screen", "quitte le plein ecran"):
        return "player", ("exitfullscreen", 0)
    if s in shortcuts:
        return "browser", shortcuts[s]
    s = re.sub(r"^bring (.+) (?:back|to the front|to front)$", r"bring back \1", s)
    s = re.sub(
        r"^(?:put|send|move) (.+) (?:in|to|into) the background$", r"minimize \1", s
    )
    for action, verbs in VERBS.items():
        m = re.fullmatch(r"(?:" + verbs + r") (.+)", s)
        if m:
            name = target(m[1])
            if name:
                if action == "close" and name in ("current", "last", "alpha"):
                    return None
                if action == "close" and name == "chrome":
                    return "close", "chrome"
                return "window", (action, name)
    m = re.fullmatch(r"(?:open|launch|start|ouvre|lance|demarre) (.+)", s)
    if m:
        item = re.sub(r"^(?:the|my|le|la|les|l) ", "", m[1])
        key = target(item) or item
        if key in LAUNCH:
            return "app", LAUNCH[key]
        if item in SITES:
            return "url", "https://" + SITES[item] + "/"
        if key == "chrome":
            return "url", "chrome://newtab/"
        if item == "youtube":
            return "url", "https://www.youtube.com/"
        if item in (
            "spotify",
            "discord",
            "steam",
            "firefox",
            "microsoft edge",
            "visual studio code",
            "vs code",
            "vlc",
            "obs studio",
            "telegram",
            "whatsapp",
            "zoom",
            "slack",
        ):
            return "shortcut", item
    volume = volume_intent(s)
    if volume:
        return volume
    if s in (
        "mute",
        "mute the sound",
        "mute volume",
        "mute the volume",
        "mute my pc",
        "mute system",
        "silence the sound",
        "coupe le son",
    ):
        return "audio", "mute"
    if s in (
        "unmute",
        "unmute the sound",
        "unmute volume",
        "unmute the volume",
        "unmute my pc",
        "remets le son",
        "reactive le son",
    ):
        return "audio", "unmute"
    if s in ("louder", "a bit louder", "turn it up", "make it louder", "plus fort"):
        return "key", "volume up"
    if s in (
        "quieter",
        "turn it down",
        "make it quieter",
        "make it softer",
        "moins fort",
    ):
        return "key", "volume down"
    m = re.fullmatch(
        r"(?:skip |go |jump )?(forward|ahead|back|backward|backwards|rewind|avance|recule)(?: by| de)? (\d{1,3}) ?(?:seconds?|secs?|s|secondes?)",
        s,
    )
    if m:
        return "player", (
            "seek",
            int(m[2])
            * (-1 if m[1] in ("rewind", "recule") or m[1].startswith("back") else 1),
        )
    m = re.fullmatch(
        r"(?:mute|unmute|coupe le son de|remets le son de) (?:the |la |this )?(?:video|youtube|player|music|musique|song)",
        s,
    )
    if m:
        return "player", ("unmute" if s.startswith(("unmute", "remets")) else "mute", 0)
    if s in (
        "restart the song",
        "restart the video",
        "start over",
        "play it again",
        "replay",
        "recommence",
        "remets au debut",
        "reprends depuis le debut",
    ):
        return "player", ("restart", 0)
    if s in (
        "what song is playing",
        "what is playing",
        "what s playing",
        "what song is this",
        "what are we listening to",
        "quelle est cette chanson",
        "c est quoi cette musique",
    ):
        return "player", ("title", 0)
    if s in (
        "pause playback",
        "pause it",
        "pause youtube",
        "stop the music",
        "pause that",
        "pause la video",
    ):
        return "key", "pause"
    if s in (
        "resume playback",
        "play it",
        "continue playing",
        "resume it",
        "resume youtube",
        "reprends la musique",
    ):
        return "key", "resume"
    if s in (
        "go back to the previous song",
        "play the previous song",
        "previous song",
        "previous track",
        "previous video",
        "chanson precedente",
    ):
        return "backtrack", -1


@dataclass(frozen=True)
class Window:
    handle: int
    pid: int
    exe: str
    title: str
    cls: str


def windows():
    result = []

    @c.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def visit(h, _):
        if not user.IsWindowVisible(h) or not user.GetWindowTextLengthW(h):
            return True
        pid = w.DWORD()
        user.GetWindowThreadProcessId(h, c.byref(pid))
        try:
            exe = psutil.Process(pid.value).name().lower()
        except psutil.Error:
            return True
        title = c.create_unicode_buffer(512)
        cls = c.create_unicode_buffer(128)
        user.GetWindowTextW(h, title, len(title))
        user.GetClassNameW(h, cls, len(cls))
        if cls.value not in (
            "Progman",
            "WorkerW",
            "Shell_TrayWnd",
            "Shell_SecondaryTrayWnd",
        ):
            result.append(Window(h, pid.value, exe, title.value, cls.value))
        return True

    user.EnumWindows(visit, 0)
    return result


class Desktop:
    def __init__(self):
        self.last = None
        self.player_pid = None

    def resolve(self, name, action):
        items = windows()
        if name == "last":
            return next(
                (item for item in items if self.last == (item.handle, item.pid)), None
            )
        if name == "current":
            return next(
                (item for item in items if item.handle == user.GetForegroundWindow()),
                None,
            )
        if name == "player":
            managed = [
                item
                for item in items
                if item.pid == self.player_pid
                and item.exe == "chrome.exe"
                and item.cls == "Chrome_WidgetWin_1"
            ]
            if managed:
                return managed[0]
            if action == "close":
                return None
            name = "chrome"
        candidates = []
        for item in items:
            if name == "alpha":
                if item.pid != os.getpid() or not item.title.startswith("Alpha  /"):
                    continue
            elif name == "calculator" and item.exe == "applicationframehost.exe":
                if item.title.lower() not in ("calculator", "calculatrice"):
                    continue
            elif item.exe != APPS[name][0]:
                continue
            if name == "explorer" and item.cls != "CabinetWClass":
                continue
            if name == "chrome" and item.cls != "Chrome_WidgetWin_1":
                continue
            candidates.append(item)
        if action in ("restore", "focus", "maximize"):
            candidates.sort(key=lambda item: self.last != (item.handle, item.pid))
        elif action == "minimize":
            candidates.sort(key=lambda item: bool(user.IsIconic(item.handle)))
        return next(iter(candidates), None)

    def browser(self, action):
        shortcuts = {
            "new": (17, 84),
            "next": (17, 9),
            "previous": (17, 16, 9),
            "reload": (17, 82),
            "back": (18, 37),
            "forward": (18, 39),
            "in": (17, 187),
            "out": (17, 189),
            "reset": (17, 48),
            "reopen": (17, 16, 84),
        }
        item = self.resolve("chrome", "browser")
        if not item:
            return "No Chrome window found."
        h = item.handle
        if user.IsIconic(h):
            user.ShowWindowAsync(h, 9)
        if user.GetForegroundWindow() != h:
            user.SetForegroundWindow(h)
        for _ in range(15):
            if user.GetForegroundWindow() == h and not user.IsIconic(h):
                break
            time.sleep(0.02)
        else:
            return "Chrome did not take focus. No shortcut sent."
        if any(user.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92)):
            return "Modifier key held. No shortcut sent."
        pressed = []
        try:
            for key in shortcuts[action]:
                if user.GetForegroundWindow() != h:
                    return "Chrome lost focus."
                user.keybd_event(key, 0, 0, 0)
                pressed.append(key)
        finally:
            for key in reversed(pressed):
                user.keybd_event(key, 0, 2, 0)
        return "Sent Chrome shortcut: " + action

    def act(self, action, name):
        item = self.resolve(name, action)
        if not item:
            return "No matching window found for " + name + "."
        h = item.handle
        if action == "close":
            if not user.PostMessageW(h, 16, 0, 0):
                return "Close request declined."
            return "Requested close of one " + item.exe + " window."
        self.last = (h, item.pid)
        if action == "focus" and not user.IsIconic(h):
            user.SetForegroundWindow(h)
        else:
            user.ShowWindowAsync(
                h, {"minimize": 6, "maximize": 3, "restore": 9, "focus": 9}[action]
            )
        return "Requested " + action + " for " + item.exe + "."


def audio(value):
    import comtypes
    from pycaw.pycaw import AudioUtilities

    comtypes.CoInitialize()
    try:
        endpoint = AudioUtilities.GetSpeakers().EndpointVolume
        if isinstance(value, tuple) and value[0] == "delta":
            current = round(endpoint.GetMasterVolumeLevelScalar() * 100)
            value = max(0, min(100, current + value[1]))
        if isinstance(value, int):
            endpoint.SetMasterVolumeLevelScalar(value / 100, None)
            return f"Volume {round(endpoint.GetMasterVolumeLevelScalar() * 100)}%"
        endpoint.SetMute(int(value == "mute"), None)
        return "Muted" if endpoint.GetMute() else "Unmuted"
    finally:
        comtypes.CoUninitialize()


def launch_shortcut(item):
    from pathlib import Path

    name = {
        "vs code": "visual studio code",
        "discord": "discord",
        "spotify": "spotify",
    }.get(item, item)
    for base in ("PROGRAMDATA", "APPDATA"):
        root = Path(os.environ[base]) / "Microsoft/Windows/Start Menu/Programs"
        for path in root.rglob("*.lnk"):
            if path.stem.lower() == name:
                os.startfile(str(path))
                return "Opened " + name
    return "No installed Start menu shortcut found for " + name


# Only named, reversible window operations are eligible for language interpretation.
def candidate(text):
    s = clean(text)
    if re.search(
        r"\b(?:not|never|don t|how|why|what|if|explain|ne|pas|comment|pourquoi|close|kill|quit|ferme|delete|remove|search|look|regarde|play|music|song|pause|quality|video|volume|open|ouvre)\b",
        s,
    ):
        return None
    if not re.search(
        r"\b(?:window|session|background|foreground|front|screen|taskbar|shrink|bigger|smaller|maximize|minimize|hide|restore|focus|tuck|out of|fenetre|ecran|plan|barre|grand|petit|reduis|masque|agrandis)\b",
        s,
    ):
        return None
    found = {
        name
        for alias, name in ALIASES.items()
        if name not in ("current", "last", "player")
        and re.search(r"\b" + re.escape(alias) + r"\b", s)
    }
    if not found and re.search(r"\b(?:youtube|player|playwright)\b", s):
        return "player"
    return next(iter(found)) if len(found) == 1 else None


CLASSIFY = """Classify the current sentence alone. Return just one word: minimize, maximize, restore, focus, or none. Only choose an action if explicitly asked to perform that single reversible window operation now. For questions about how, other actions, negations, text to repeat, unclear requests or multiple steps return none. Do not use tools."""
