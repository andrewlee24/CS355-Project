import unittest
from types import SimpleNamespace
from unittest.mock import patch

from ScrollableFrame import ScrollableFrame


class FakeCanvas:
    def __init__(self):
        self.calls = []

    def xview(self, *args):
        if args:
            self.calls.append(("x", args))
        return (0.0, 0.5)

    def yview(self, *args):
        if args:
            self.calls.append(("y", args))
        return (0.0, 0.5)

    def xview_scroll(self, *args):
        self.calls.append(("x_scroll", args))

    def yview_scroll(self, *args):
        self.calls.append(("y_scroll", args))


class FakeScrollableFrame:
    def __init__(self):
        self._parent_canvas = FakeCanvas()
        self._shift_pressed = False
        self._wheel_remainders = {"x": 0.0, "y": 0.0}

    def _check_if_valid_scroll(self, widget):
        return True


class ScrollableFrameWheelTests(unittest.TestCase):
    def test_windows_accumulates_small_trackpad_deltas(self):
        frame = FakeScrollableFrame()
        event = SimpleNamespace(widget=object(), delta=2)
        with patch("ScrollableFrame.sys.platform", "win32"):
            for _ in range(3):
                ScrollableFrame._mouse_wheel_all(frame, event)

        self.assertEqual(frame._parent_canvas.calls, [("y", ("scroll", -1, "units"))])

    def test_macos_scrolls_using_trackpad_delta(self):
        frame = FakeScrollableFrame()
        event = SimpleNamespace(widget=object(), delta=-2)
        with patch("ScrollableFrame.sys.platform", "darwin"):
            ScrollableFrame._mouse_wheel_all(frame, event)

        self.assertEqual(frame._parent_canvas.calls, [("y", ("scroll", 2, "units"))])


if __name__ == "__main__":
    unittest.main()
