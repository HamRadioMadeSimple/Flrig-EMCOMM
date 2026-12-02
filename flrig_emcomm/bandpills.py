"""Round "pill" buttons for the band row under the tabs.

Tk's own buttons are square, so each pill is drawn on a small Canvas: a rounded
outline with bold text. They look different from the square tab buttons above,
which is the point. The picked band is drawn tinted blue.
"""
import tkinter as tk

# Pill colours per theme: (outline, text, picked fill, picked outline, picked text, hover fill)
PILL_COLORS = {
    "light": ("#475162", "#1f2733", "#dbe7ff", "#2563eb", "#1d4ed8", "#d6dde6"),
    "dark": ("#8d9ab0", "#e6ebf2", "#1e3a6e", "#3b7bff", "#cfe0ff", "#2a3240"),
}
# The "All" pill is green so the way back to every band is easy to find: solid green
# (the Launch green) while it's in use, a green outline and text while a band is picked.
ALL_COLORS = {
    "light": ("#16a34a", "#15803d", "#22c55e", "#04140a", "#dcfce7"),
    "dark": ("#22d160", "#45f07f", "#22d160", "#03120a", "#13351f"),
}
HAM_GROUP, BC_GROUP, OTHER_GROUP = "Ham", "Broadcast", "Other"


def band_group(name):
    """Which part of the band row a band goes in."""
    if name.endswith(" BC"):
        return BC_GROUP
    if name.endswith("m") and name[:-1].replace(".", "").replace("c", "").isdigit():
        return HAM_GROUP
    return OTHER_GROUP


def pill_text(name):
    """'49m BC' shows as '49m' (the Broadcast label says what it is); 'MW BC' as 'MW'."""
    return name[:-3] if name.endswith(" BC") else name


class Pill(tk.Canvas):
    def __init__(self, master, text, command, font, bg, theme, all_pill=False):
        self._all = all_pill
        self._font = font
        self._text = text
        self._command = command
        self._picked = False
        self._hover = False
        self._theme = theme
        width = font.measure(text) + 26
        height = font.metrics("linespace") + 10
        super().__init__(master, width=width, height=height, bg=bg, highlightthickness=0,
                         bd=0, cursor="hand2", takefocus=0)
        self.bind("<Button-1>", lambda ev: self._command())
        self.bind("<Enter>", lambda ev: self._set_hover(True))
        self.bind("<Leave>", lambda ev: self._set_hover(False))
        self._draw()

    def _set_hover(self, on):
        self._hover = on
        self._draw()

    def set_picked(self, on):
        if on != self._picked:
            self._picked = on
            self._draw()

    def _draw(self):
        line, text, pick_fill, pick_line, pick_text, hover_fill = PILL_COLORS.get(
            self._theme, PILL_COLORS["light"])
        if self._all:
            line, text, pick_fill, pick_text, hover_fill = ALL_COLORS.get(
                self._theme, ALL_COLORS["light"])
            pick_line = pick_fill
        w, h = int(self["width"]), int(self["height"])
        if self._picked:
            fill, outline, colour = pick_fill, pick_line, pick_text
        else:
            fill, outline, colour = (hover_fill if self._hover else ""), line, text
        self.delete("all")
        r = (h - 4) / 2   # fully round ends
        x0, y0, x1, y1 = 2, 2, w - 2, h - 2
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
               x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        self.create_polygon(pts, smooth=True, splinesteps=12, fill=fill, outline=outline,
                            width=2)
        self.create_text(w / 2, h / 2, text=self._text, font=self._font, fill=colour)
