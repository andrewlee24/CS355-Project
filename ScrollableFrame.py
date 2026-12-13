import sys

import customtkinter as ctk


class ScrollableFrame(ctk.CTkScrollableFrame):
    def __init__(self, *args, **kwargs):
        self._wheel_remainders = {"x": 0.0, "y": 0.0}
        super().__init__(*args, **kwargs)

    def _mouse_wheel_all(self, event):
        if not self._check_if_valid_scroll(event.widget):
            return

        horizontal = self._shift_pressed
        axis = "x" if horizontal else "y"
        canvas = self._parent_canvas
        view = canvas.xview if horizontal else canvas.yview
        if view() == (0.0, 1.0):
            return

        if sys.platform.startswith("win"):
            self._wheel_remainders[axis] -= event.delta / 6
            units = int(self._wheel_remainders[axis])
            self._wheel_remainders[axis] -= units
            if units:
                view("scroll", units, "units")
        elif sys.platform == "darwin":
            view("scroll", -event.delta, "units")
        else:
            direction = -1 if event.num == 4 else 1
            if horizontal:
                canvas.xview_scroll(direction, "units")
            else:
                canvas.yview_scroll(direction, "units")
