"""Explicit video volume commands never fall back to the system mixer."""

import re
import time
from . import desktop


def intent(text):
    s = desktop.clean(text)
    s = re.sub(r"\byou tube\b", "youtube", s)
    s = re.sub(r"\byoutube s\b", "youtube", s)
    if not re.search(r"\b(youtube|video|player|mixtape ?tray|lecteur)\b", s):
        return None
    target = "mixtape" if "mixtape" in s else "youtube"
    app = r"(?:youtube(?: music)?|video|player|mixtape ?tray|lecteur|this)"
    s = re.sub(
        r"\b(?:directly|in particular|svp|s il vous plait|s il te plait)\b", "", s
    )
    s = " ".join(s.split())
    s = re.sub(
        rf"\b(?:on|in|for|of|sur|de|du|dans) (?:(?:the|la|le|my) )?{app}\b", "", s
    )
    if re.search(r"\b(volume|sound|son)\b", s):
        s = re.sub(rf"\b{app}\b", "", s)
    else:
        s = re.sub(rf"\b{app}\b", "volume", s)
    command = desktop.volume_intent(" ".join(s.split()))
    if command is None:
        return None
    kind, arg = command
    if kind == "key":
        arg = ("delta", 10 if arg == "volume up" else -10)
    return "video_volume", (target, arg)


def level(current, amount):
    if isinstance(amount, tuple):
        amount = round(current) + amount[1]
    return max(0, min(100, amount))


def external_window(target, managed_pid):
    candidates = []
    for win in desktop.windows():
        if win.pid == managed_pid:
            continue
        if win.exe == "mixtapetray.exe" or (
            target != "mixtape"
            and win.exe in ("chrome.exe", "msedge.exe", "firefox.exe", "brave.exe")
            and "youtube" in win.title.lower()
        ):
            candidates.append(win)
    if not candidates:
        return None
    candidates.sort(key=lambda win: bool(desktop.user.IsIconic(win.handle)))
    return candidates[0]


def set_slider(node, amount, win):
    r = node.iface_range_value
    if r.CurrentIsReadOnly or r.CurrentMinimum != 0 or r.CurrentMaximum != 100:
        raise ValueError("YouTube slider unavailable.")
    before = round(r.CurrentValue)
    goal = level(before, amount)
    if before != goal:
        try:
            r.SetValue(float(goal))
        except Exception:
            pass
        for _ in range(12):
            time.sleep(0.05)
            if round(r.CurrentValue) == goal:
                break
    if round(r.CurrentValue) != goal:
        u = desktop.user
        if u.IsIconic(win.handle):
            return "Restore the YouTube window to change volume."
        if u.GetForegroundWindow() != win.handle:
            u.SetForegroundWindow(win.handle)
        node.element_info.element.SetFocus()
        time.sleep(0.15)
        for _ in range(20):
            current = round(r.CurrentValue)
            if current == goal or abs(goal - current) < 3:
                break
            if (
                u.GetForegroundWindow() != win.handle
                or not node.element_info.element.CurrentHasKeyboardFocus
                or any(u.GetAsyncKeyState(k) & 0x8000 for k in (16, 17, 18, 91, 92))
            ):
                break
            key = 38 if goal > current else 40
            u.keybd_event(key, 0, 0, 0)
            u.keybd_event(key, 0, 2, 0)
            time.sleep(0.15)
            updated = round(r.CurrentValue)
            if abs(goal - updated) >= abs(goal - current):
                break
    actual = round(r.CurrentValue)
    if actual != goal:
        return f"YouTube volume reads {actual}% (requested {goal}%). Windows volume unchanged."
    return (
        f"YouTube volume {actual}%."
        if before != goal
        else f"YouTube volume already at {actual}%."
    )


def external(win, amount):
    from pywinauto import Desktop

    if not any(w.handle == win.handle and w.pid == win.pid for w in desktop.windows()):
        return "The YouTube window changed."
    root = Desktop(backend="uia").window(handle=win.handle).wrapper_object()
    controls = [
        n
        for n in root.descendants(control_type="Slider")
        if n.is_enabled() and "ytp-volume-panel" in n.element_info.class_name.split()
    ]
    if len(controls) != 1:
        return "I couldn't identify a single YouTube volume slider. Open the video tab and try again."
    return set_slider(controls[0], amount, win)


def adjust(player, target, amount, managed_pid, controller):
    win = external_window(target, managed_pid)
    managed = target != "mixtape" and player.available()
    if managed and (
        not win
        or desktop.user.IsIconic(win.handle)
        or next(
            (
                w.pid
                for w in desktop.windows()
                if w.pid in (win.pid, managed_pid)
                and not desktop.user.IsIconic(w.handle)
            ),
            None,
        )
        == managed_pid
    ):
        return player.control("volume", amount)
    if not win:
        return "No YouTube player found. Windows volume unchanged."

    def job():
        try:
            controller.events.put(external(win, amount))
        except Exception:
            controller.events.put(
                "Could not set YouTube volume. Windows volume unchanged."
            )

    controller.jobs.put(job)
    return None
