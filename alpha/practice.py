"""Disposable native Windows controls to try with Alpha. No network or file actions."""

import win32gui as gui
import win32con as win


def event(hwnd, msg, wp, lp):
    if msg == win.WM_DESTROY:
        gui.PostQuitMessage(0)
        return 0
    return gui.DefWindowProc(hwnd, msg, wp, lp)


def main():
    cls = gui.WNDCLASS()
    cls.lpszClassName = "AlphaFreefallPractice"
    cls.lpfnWndProc = event
    cls.hbrBackground = win.COLOR_WINDOW + 1
    cls.hCursor = gui.LoadCursor(0, win.IDC_ARROW)
    gui.RegisterClass(cls)
    h = gui.CreateWindow(
        cls.lpszClassName,
        "Alpha Practice",
        win.WS_OVERLAPPEDWINDOW | win.WS_VISIBLE,
        80,
        80,
        470,
        245,
        0,
        0,
        0,
        None,
    )

    def add(kind, text, y, style, key):
        return gui.CreateWindow(
            kind,
            text,
            win.WS_VISIBLE | win.WS_CHILD | style,
            20,
            y,
            410,
            30,
            h,
            key,
            0,
            None,
        )

    add("Static", "Hey Alpha, turn on captions and dark mode.", 15, 0, 1)
    add("Button", "Enable captions", 58, win.BS_AUTOCHECKBOX, 2)
    add("Button", "Dark mode", 98, win.BS_AUTOCHECKBOX, 3)
    add("Button", "Show notifications", 138, win.BS_AUTOCHECKBOX, 4)
    gui.PumpMessages()


if __name__ == "__main__":
    main()
