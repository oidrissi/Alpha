import unittest
from unittest.mock import patch
from alpha import __main__ as app


class Commands(unittest.TestCase):
    def test_phrasing(self):
        for phrase, expected in [
            ("Can you pause the video?", ("key", "pause")),
            ("Can you please close the Chrome?", ("close", "chrome")),
            ("Can you close the browser?", ("close", "chrome")),
            ("Can you play me some music?", ("play", "music")),
            ("Open Chrome and play some riddim on YouTube.", ("play", "riddim")),
            ("Can you lower the quality of the video to 144?", ("quality", 144)),
            ("Set video quality to 720p", ("quality", 720)),
            ("Quality 1080 p", ("quality", 1080)),
            ("Volume up", ("key", "volume up")),
            ("What next?", ("ask", "What next?")),
            ("Look at my screen", ("screen", "Look at my screen")),
        ]:
            with self.subTest(phrase=phrase):
                self.assertEqual(app.route(phrase), expected)

    def test_media_context_expires(self):
        with (
            patch.object(app, "music_until", 50),
            patch.object(app.time, "monotonic", side_effect=[49, 51]),
        ):
            self.assertEqual(app.route("Change it"), ("youtube", 1))
            self.assertEqual(app.route("Change it")[0], "ask")

    @patch.object(app, "say")
    def test_followup(self, say):
        with (
            patch.object(app, "reply_until", 0),
            patch.object(app.time, "monotonic", return_value=30),
        ):
            app.finish_reply("Done.")
            self.assertEqual(app.reply_until, 0)
            app.finish_reply(
                "Do you mean **Overgeared**, the Korean web novel or manhwa? Tell me whether you want me to open the novel or the comic."
            )
            self.assertEqual(app.reply_until, 42)
            app.finish_reply("Which genre?")
            self.assertEqual(app.reply_until, 42)
            app.submit("Stop speaking")
            self.assertEqual(app.reply_until, 0)
            app.interrupt.clear()

    def test_change_on_youtube(self):
        with patch.object(app, "music_until", float("inf")):
            for phrase in [
                "Play another music.",
                "Change it.",
                "Can you change it?",
                "Next track",
            ]:
                self.assertEqual(app.route(phrase), ("youtube", 1))
            self.assertEqual(app.route("Previous track"), ("youtube", -1))

    def test_french(self):
        for phrase, expected in [
            ("Baisse le volume.", ("key", "volume down")),
            ("Peux-tu mettre la vidéo en pause ?", ("key", "pause")),
            ("Mets du riddim sur YouTube.", ("play", "riddim")),
            ("Mets la qualité en 144p.", ("quality", 144)),
            ("Ouvrez YouTube", ("url", "https://www.youtube.com/")),
            ("Regarde mon écran", ("screen", "Regarde mon écran")),
        ]:
            self.assertEqual(app.route(phrase), expected)
        self.assertTrue(app.voices.french("Que veux-tu écouter maintenant ?"))
        self.assertFalse(app.voices.french("What would you like to hear next?"))

    def test_screen_to_music(self):
        body, title = app.unpack_vision("Je vois YouTube.\nTRACK: Silcrow - THEM CATS")
        self.assertEqual(body, "Je vois YouTube.")
        with (
            patch.object(app, "screen_track", title),
            patch.object(app, "screen_until", float("inf")),
        ):
            self.assertEqual(app.route("Can you go to the next song?"), ("advance", 1))
            self.assertEqual(
                app.route(
                    "Can you open that song on something you can actually control?"
                ),
                ("play", "Silcrow - THEM CATS"),
            )
            self.assertEqual(app.route("Joue cette chanson."), ("play", title))
        self.assertEqual(app.unpack_vision("Hello\nTRACK: unknown")[1], "")
        self.assertEqual(app.route("Play that song.")[0], "ask")

    def test_private_address(self):
        with self.assertRaises(ValueError):
            app.browse("127.0.0.1")

    def test_wake(self):
        self.assertEqual(app.wake.sub("", "Hey Alpha, open Chrome"), "open Chrome")
        self.assertIsNone(app.wake.match("open Chrome"))
