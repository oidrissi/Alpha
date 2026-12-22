import threading
import unittest
from unittest.mock import Mock, patch

from alpha import freefall_bridge as f


class FreefallTests(unittest.TestCase):
    def setUp(self):
        self.target = Mock()
        self.target.window.exe = "fixture.exe"
        self.cancel = threading.Event()
        self.data = dict(role="AXCheckBox", title="Captions")
        self.row = f.Control(Mock(), ("initial",), self.data)
        self.table = {1: self.data}

    def test_real_gate_and_parser(self):
        self.assertEqual(
            f.validate("press #1", self.table, "enable captions")[1].action, "allow"
        )
        self.assertEqual(
            f.validate("press #1", {1: dict(role="AXButton", title="Send")}, "send")[
                1
            ].action,
            "confirm",
        )
        for line in (
            "press #2",
            "click 5 6",
            "press ctrl+x",
            'type #1 "x"',
            "press #1\npress #1",
        ):
            with self.assertRaises(ValueError):
                f.validate(line, self.table, "enable captions")

    def test_field_constraint(self):
        table = {1: dict(role="AXTextField", title="Query")}
        with self.assertRaises(ValueError):
            f.validate('type #1 "unexpected"', table, "search")
        self.assertEqual(
            f.validate('type #1 "Hello"', table, "Enter Hello")[0].verb, "el_type"
        )

    def test_preview_review_stop(self):
        for mode, approved in (
            ("preview", False),
            ("review", False),
            ("review", True),
            ("auto", True),
        ):
            planner = Mock()
            planner.ask.side_effect = ["press #1", 'done "Finished"']
            with (
                patch.object(
                    f,
                    "snapshot",
                    return_value=({1: self.row}, self.table, ["Captions"]),
                ),
                patch.object(f, "execute") as action,
            ):
                f.run(
                    self.target,
                    "enable captions",
                    mode,
                    self.cancel,
                    Mock(),
                    lambda detail: approved,
                    planner,
                )
                self.assertEqual(action.call_count, int(approved))
        self.cancel.set()
        with patch.object(f, "snapshot") as read:
            f.run(self.target, "test", "auto", self.cancel, Mock(), Mock(), Mock())
            read.assert_not_called()

    def test_stale(self):
        with patch.object(
            f, "describe", return_value=f.Control(Mock(), ("changed",), self.data)
        ):
            with self.assertRaises(RuntimeError):
                f.execute(self.target, self.row, Mock(), self.cancel)
        self.row.node.iface_toggle.Toggle.assert_not_called()

    def test_voice_prefix(self):
        self.assertTrue(f.PREFIX.match("Free fall, do that"))
        self.assertTrue(f.PREFIX.match("Mode agent, coche la case"))
        self.assertFalse(f.PREFIX.match("Tell me about freefall"))
