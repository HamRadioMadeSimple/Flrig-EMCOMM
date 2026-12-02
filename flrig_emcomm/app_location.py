"""Where distances are measured from: the home chip in the search row, the "Where are
you?" reminder strip, and the location window (also used for going portable)."""
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter import font as tkfont

from . import APP_NAME, homeloc
from .geo import latlon_to_grid, parse_location
from .look import THEMES, fit_on_monitor, set_titlebar_dark

# chip colours per theme: (outline, text) at home / portable
CHIP_COLORS = {"light": (("#2563eb", "#1d4ed8"), ("#c26a00", "#8a4b00")),
               "dark": (("#3b7bff", "#cfe0ff"), ("#f59e0b", "#fcd34d"))}


class LocationMixin:
    # ---------------------------------------------------------------- home chip
    def _draw_home_chip(self):
        c = self.home_chip
        st = self.data["settings"]
        text = homeloc.chip_text(st)
        home, port = CHIP_COLORS.get(self._theme_name, CHIP_COLORS["light"])
        line, colour = port if homeloc.is_portable(st) else home
        font = tkfont.Font(font=self.search_clear.cget("font"))
        w = font.measure("◉ " + text) + 28
        h = font.metrics("linespace") + 10
        c.configure(width=w, height=h)
        c.delete("all")
        r = (h - 4) / 2
        x0, y0, x1, y1 = 2, 2, w - 2, h - 2
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1,
               x1 - r, y1, x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        c.create_polygon(pts, smooth=True, splinesteps=12, fill=self.pal["input"],
                         outline=line, width=2)
        c.create_text(w / 2, h / 2, text="◉ " + text, font=font, fill=colour)

    def _home_changed(self, msg):
        self._persist()
        self._draw_home_chip()
        self._show_home_strip()
        self.refresh_all()
        self._show_details()
        self._set_status(msg)

    # ---------------------------------------------------------- reminder strip
    def _build_home_strip(self):
        p = self.pal
        self.home_strip = tk.Frame(self, bg="#fff4d6", highlightthickness=1,
                                   highlightbackground=p["warn"])
        tk.Label(self.home_strip, text="⚠  Where are you?", bg="#fff4d6", fg="#5a3d00",
                 font=self.search_clear.cget("font")).pack(side="left", padx=(10, 6), pady=6)
        self.home_strip_msg = tk.Label(self.home_strip, bg="#fff4d6", fg="#5a3d00")
        self.home_strip_msg.pack(side="left", pady=6)
        ttk.Button(self.home_strip, text="Not now", command=self._hide_home_strip
                   ).pack(side="right", padx=(4, 8), pady=4)
        ttk.Button(self.home_strip, text="Set my location", style="Warn.TButton",
                   command=lambda: self.open_location(first_start=True)
                   ).pack(side="right", pady=4)
        self._strip_hidden = False

    def _show_home_strip(self):
        st = self.data["settings"]
        if st.get("home_set", True) or self._strip_hidden:
            self.home_strip.pack_forget()
            return
        self.home_strip_msg.configure(
            text=f"Distances are measured from {st['home_label']} until you set your location.")
        self.home_strip.pack(fill="x", padx=12, pady=(0, 6), before=self.nb)

    def _hide_home_strip(self):
        self._strip_hidden = True   # until the next start
        self.home_strip.pack_forget()

    # ---------------------------------------------------------- location window
    def set_home(self, first_start=False):   # Rig > Home location, and the first start
        self.open_location(first_start=first_start)

    def open_location(self, first_start=False):
        st = self.data["settings"]
        if first_start:
            st["home_asked"] = True
            self._persist()
        LocationWindow(self, first_start)


class LocationWindow(tk.Toplevel):
    def __init__(self, app, first_start):
        super().__init__(app)
        self.app = app
        st = app.data["settings"]
        self.title("Your location")
        self.transient(app)
        self.configure(bg=app.pal["bg"])
        self.resizable(False, False)
        f = ttk.Frame(self, padding=16)
        f.pack(fill="both", expand=True)
        intro = ("Welcome! Where is your station? It's used to show how far away stations are."
                 if first_start or not st.get("home_set", True)
                 else "Where are you operating from? Distances are measured from here.")
        ttk.Label(f, text=intro, wraplength=420).pack(anchor="w", pady=(0, 10))

        ttk.Label(f, text="Grid square, or latitude, longitude", style="Key.TLabel").pack(anchor="w")
        self.v_where = tk.StringVar(value="" if first_start else latlon_to_grid(
            st["home_lat"], st["home_lon"], 6))
        e = ttk.Entry(f, textvariable=self.v_where, width=36)
        e.pack(anchor="w", fill="x", pady=(2, 2))
        ttk.Label(f, text="Examples: FM05 (Raleigh) · DN40 (Salt Lake City) · 39.29, -76.61",
                  style="Muted.TLabel").pack(anchor="w")
        ttk.Label(f, text="Name for this place (optional)", style="Key.TLabel").pack(anchor="w",
                                                                                   pady=(10, 0))
        self.v_name = tk.StringVar(value="" if first_start else st["home_label"])
        ttk.Entry(f, textvariable=self.v_name, width=36).pack(anchor="w", fill="x", pady=(2, 0))

        recent = [p for p in st.get("recent_places", [])]
        if recent:
            ttk.Label(f, text="Recent places", style="Key.TLabel").pack(anchor="w", pady=(12, 4))
            row = ttk.Frame(f)
            row.pack(anchor="w")
            for p in recent:
                grid = latlon_to_grid(p["lat"], p["lon"])
                text = grid if p["label"].upper() == grid else f"{grid} {p['label']}"
                ttk.Button(row, text=text, style="Tab.TButton",
                           command=lambda p=p: self._fill(p)).pack(side="left", padx=(0, 4))

        self.v_make_home = tk.BooleanVar(value=first_start or not st.get("home_set", True))
        ttk.Checkbutton(f, text="Make this my home location (not just while portable)",
                        variable=self.v_make_home).pack(anchor="w", pady=(12, 0))

        btns = ttk.Frame(f)
        btns.pack(fill="x", pady=(14, 0))
        ttk.Button(btns, text="Use this location", style="Go.TButton",
                   command=self._use).pack(side="right")
        if homeloc.is_portable(st):
            h = st["saved_home"]
            ttk.Button(btns, text=f"Back to home ({latlon_to_grid(h['lat'], h['lon'])})",
                       style="Warn.TButton", command=self._back_home).pack(side="right", padx=(0, 6))
        ttk.Button(btns, text="Cancel", command=self.destroy).pack(side="left")
        self.bind("<Return>", lambda ev: self._use())
        self.bind("<Escape>", lambda ev: self.destroy())
        set_titlebar_dark(self, app.pal is THEMES["dark"])
        self.update_idletasks()
        _, _, x, y = fit_on_monitor(app, self.winfo_reqwidth(), self.winfo_reqheight(),
                                    app.winfo_rootx() + 160, app.winfo_rooty() + 140)
        self.geometry(f"+{x}+{y}")
        e.focus_set()
        e.icursor("end")

    def _fill(self, p):
        self.v_where.set(latlon_to_grid(p["lat"], p["lon"], 6))
        self.v_name.set(p["label"])

    def _use(self):
        try:
            lat, lon = parse_location(self.v_where.get())
        except ValueError:
            messagebox.showerror(APP_NAME, "That isn't a grid square (like FM05) or a "
                                 "latitude, longitude pair (like 39.29, -76.61).", parent=self)
            return
        st = self.app.data["settings"]
        make_home = self.v_make_home.get()
        homeloc.use_location(st, lat, lon, self.v_name.get(), make_home=make_home)
        where = homeloc.chip_text(st).split(": ", 1)[1]
        self.destroy()
        self.app._home_changed(f"{'Home set to' if make_home else 'Portable at'} {where}. "
                               "Distances updated.")

    def _back_home(self):
        st = self.app.data["settings"]
        homeloc.back_home(st)
        self.destroy()
        self.app._home_changed(f"Back home: {homeloc.chip_text(st).split(': ', 1)[1]}. "
                               "Distances updated.")
