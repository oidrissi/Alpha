import unittest
from unittest.mock import patch

from alpha import __main__ as a
from alpha.desktop import Desktop, Window, candidate


class DesktopTests(unittest.TestCase):
    def test_requests(self):
        for phrase, action, name in [
            ("Can you minimize the Chrome session?", "minimize", "player"),
            (
                "Could you please minimise the Chrome window for me?",
                "minimize",
                "chrome",
            ),
            ("Put Chrome in the background", "minimize", "chrome"),
            ("Bring it back", "restore", "last"),
            ("Restore the browser", "restore", "chrome"),
            ("Maximize the YouTube window", "maximize", "player"),
            ("Switch to Spotify", "focus", "spotify"),
            ("Minimize yourself", "minimize", "alpha"),
            ("Peux-tu r\u00e9duire la fen\u00eatre de Chrome ?", "minimize", "chrome"),
            ("Agrandis le navigateur", "maximize", "chrome"),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(a.route(phrase), ("window", (action, name)))

    def test_media(self):
        for phrase, expected in [
            ("Set the volume to 30%", ("audio", 30)),
            ("Mute the video", ("player", ("mute", 0))),
            ("Unmute", ("audio", "unmute")),
            ("Skip forward 30 seconds", ("player", ("seek", 30))),
            ("Recule de 15 secondes", ("player", ("seek", -15))),
            ("Open a new tab", ("browser", "new")),
            ("Ouvre les parametres", ("app", "ms-settings:")),
        ]:
            self.assertEqual(a.route(phrase), expected)

    def test_target(self):
        d = Desktop()
        d.player_pid = 123
        other = Window(8, 122, "chrome.exe", "Work", "Chrome_WidgetWin_1")
        music = Window(9, 123, "chrome.exe", "Music", "Chrome_WidgetWin_1")
        with patch("alpha.desktop.windows", return_value=[other, music]):
            self.assertEqual(d.resolve("player", "minimize"), music)
            d.last = (8, 122)
            self.assertEqual(d.resolve("last", "restore"), other)
            d.last = (9, 222)
            self.assertIsNone(d.resolve("last", "restore"))

    def test_negatives(self):
        for phrase in (
            "How do I minimize Chrome?",
            "Do not minimize Chrome",
            "If I minimize Chrome will music stop?",
            "Close it",
            "Close everything",
            "Set volume to 180%",
        ):
            self.assertEqual(a.route(phrase)[0], "ask")
            self.assertIsNone(candidate(phrase))


class VolumeTests(unittest.TestCase):
    def test_volume_requests(self):
        for phrase in (
            "Change the volume up.",
            "Could you turn up my volume please?",
            "Raise the system volume",
            "Make it a little louder",
            "Increase the volume",
        ):
            self.assertEqual(a.route(phrase), ("key", "volume up"), phrase)
        for phrase in (
            "Change volume down",
            "Turn down the sound",
            "Baisse un peu le volume",
        ):
            self.assertEqual(a.route(phrase), ("key", "volume down"), phrase)
        for phrase in (
            "Raise it by 10%",
            "Volume up 10",
            "Augmente le son de 10 pour cent",
        ):
            self.assertEqual(a.route(phrase), ("audio", ("delta", 10)), phrase)
        self.assertEqual(a.route("Lower the volume to 10%"), ("audio", 10))
        self.assertEqual(a.route("Lower the volume by 10%"), ("audio", ("delta", -10)))
        for phrase in (
            "Don't change the volume up",
            "How do I turn up my volume?",
            "Raise it by 110%",
        ):
            self.assertEqual(a.route(phrase)[0], "ask")

    def test_local_dispatch(self):
        with patch.object(a, "USER") as user, patch.object(a.tasks, "put") as chat:
            a.submit("Change the volume up.")
            self.assertEqual(user.keybd_event.call_count, 6)
            user.keybd_event.assert_any_call(175, 0, 0, 0)
            chat.assert_not_called()
        a.interrupt.clear()

    def test_bounds(self):
        from alpha.desktop import audio

        with patch("pycaw.pycaw.AudioUtilities.GetSpeakers") as speakers:
            endpoint = speakers.return_value.EndpointVolume
            for start, delta, expected in (
                (0.96, 10, 1),
                (0.03, -10, 0),
                (0.35, 10, 0.45),
            ):
                endpoint.GetMasterVolumeLevelScalar.return_value = start
                audio(("delta", delta))
                endpoint.SetMasterVolumeLevelScalar.assert_called_with(expected, None)
