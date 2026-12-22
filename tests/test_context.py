from unittest import TestCase
from unittest.mock import Mock, patch

from alpha import __main__ as a
from alpha import media_control as m


class TestContext(TestCase):
    def test_player_wins_over_pinned_app(self):
        with (
            patch.object(a.agent, "target", Mock()),
            patch.object(a.agent, "start") as start,
            patch.object(a.media, "put") as send,
        ):
            for phrase in (
                "Freefall, play my video.",
                "Play my video.",
                "Can you play this video?",
                "Reprends ma vid\u00e9o.",
            ):
                a.submit(phrase)
                send.assert_called_with(("transport", "resume"))
            self.assertEqual(send.call_count, 4)
            start.assert_not_called()
        a.interrupt.clear()

    def test_disambiguation(self):
        one = m.Source("browser", "One track", None)
        two = m.Source("player", "Other video", None)
        self.assertIs(m.choose([one, two], ["Other video - YouTube"]), two)
        self.assertIsNone(m.choose([one, two], ["Alpha"]))
        self.assertIs(m.choose([one], []), one)

    def test_already_playing(self):
        s = Mock()
        s.get_playback_info.return_value.playback_status.name = "PLAYING"
        with (
            patch.object(
                m, "available", return_value=[m.Source("webview", "Example", s)]
            ),
            patch.object(m, "visual_choice") as vision,
        ):
            self.assertIn("Playing", m.transport(Mock(), "resume", Mock()))
            s.try_play_async.assert_not_called()
            vision.assert_not_called()

    def test_no_magic_word(self):
        with patch.object(a.agent, "start") as start:
            a.submit("Can you turn on captions and dark mode?")
            start.assert_called_once()
        a.interrupt.clear()


class ScopedTests(TestCase):
    def test_scope(self):
        for phrase, expected in [
            ("Can you turn the volume up on YouTube?", ("delta", 10)),
            ("Lower the YouTube volume by 20 percent", ("delta", -20)),
            ("Set the volume on YouTube to 55%", 55),
            ("Baisse le son sur YouTube", ("delta", -10)),
            ("Make YouTube louder", ("delta", 10)),
        ]:
            self.assertEqual(
                a.route(phrase), ("video_volume", ("youtube", expected)), phrase
            )
        with (
            patch.object(a.media, "put") as media,
            patch.object(a.tasks, "put") as chat,
            patch.object(a, "USER") as keys,
        ):
            a.submit("Can you turn the volume up on YouTube?")
            media.assert_called_once_with(("video_volume", ("youtube", ("delta", 10))))
            keys.keybd_event.assert_not_called()
            chat.assert_not_called()
        a.interrupt.clear()

    def test_fresh_screen(self):
        for phrase in (
            "Can you see my screen?",
            "Can you see my screen now?",
            "Tu vois mon \u00e9cran maintenant ?",
            "What do you see on my screen?",
        ):
            self.assertEqual(a.route(phrase), ("screen", phrase))
        for phrase in (
            "How can you see my screen?",
            "Don't look at my screen",
            "Can other people see my screen?",
        ):
            self.assertEqual(a.route(phrase)[0], "ask")


class VolumeFollowupTests(TestCase):
    def test_absolute_target_keeps_youtube_scope(self):
        self.assertEqual(
            a.route("Can you lower the volume directly on YouTube?"),
            ("video_volume", ("youtube", ("delta", -10))),
        )
        with (
            patch.object(a.time, "monotonic", return_value=50),
            patch.object(a, "video_volume_until", 100),
        ):
            self.assertEqual(
                a.route("Can you lower the volume to 50%?"),
                ("video_volume", ("youtube", 50)),
            )
            self.assertEqual(
                a.route("Turn the volume up."),
                ("video_volume", ("youtube", ("delta", 10))),
            )
        with (
            patch.object(a.time, "monotonic", return_value=101),
            patch.object(a, "video_volume_until", 100),
        ):
            self.assertEqual(a.route("Lower the volume to 50%?"), ("audio", 50))
