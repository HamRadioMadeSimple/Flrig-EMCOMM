"""Themes, text size and frequency display format."""

import tkinter as tk
from tkinter import font as tkfont

from . import look
from .columns import ALL_COLS, COLDEFS
from .freq import FREQ_FMT, FREQ_FORMATS, fmt_readout
from .look import THEMES, fit_on_monitor, set_titlebar_dark, windows_prefers_dark
from .schedtime import TARGETS as SCHED_TARGETS, convert


class LookMixin:
    # ------------------------------------------------------------ theme
    def resolve_theme(self):
        """Light or Dark. Lists from before 1.21 may say "system": that is decided once
        (from Windows' own setting) and then kept as Light or Dark."""
        st = self.data["settings"]
        t = st.get("theme", "light")
        if t not in THEMES:
            t = st["theme"] = "dark" if windows_prefers_dark() else "light"
        return t

    def set_theme(self, value):
        self.data["settings"]["theme"] = value
        self.theme_var.set(value)
        self._persist()
        # keep the window exactly where and how big it is: re-theming the title bar on
        # Windows hides and re-shows the window, which used to change its size
        zoomed = self.state() == "zoomed"
        geom = self.geometry()
        self.apply_theme()
        self.update_idletasks()
        if zoomed:
            self.state("zoomed")
        else:
            self.geometry(geom)

    def _draw_theme_switch(self):
        """Header switch: '☀ Light | ☾ Dark', the theme in use filled in white."""
        c = self.theme_switch
        dark = self.resolve_theme() == "dark"
        font = tkfont.Font(font=self._pill_font)
        halves = ("\u2600 Light", "\u263e Dark")
        hw = max(font.measure(t) for t in halves) + 26
        h = font.metrics("linespace") + 12
        w = hw * 2
        c.configure(width=w + 4, height=h + 4, bg=self.pal["hdr"])
        c.delete("all")
        r = h / 2

        def pill(x0, x1, **kw):
            pts = [x0 + r, 2, x1 - r, 2, x1, 2, x1, 2 + r, x1, h + 2 - r, x1, h + 2,
                   x1 - r, h + 2, x0 + r, h + 2, x0, h + 2, x0, h + 2 - r, x0, 2 + r, x0, 2]
            c.create_polygon(pts, smooth=True, splinesteps=12, **kw)
        pill(2, w + 2, fill=self.pal["hdr"], outline="#e6edf3", width=2)
        on = (hw + 2, w + 2) if dark else (2, hw + 2)
        pill(*on, fill="#e6edf3", outline="#e6edf3", width=2)
        for i, t in enumerate(halves):
            picked = (i == 1) == dark
            c.create_text(2 + hw * i + hw / 2, h / 2 + 2, text=t, font=font,
                          fill="#0d1117" if picked else "#e6edf3")
        self._switch_half = hw + 2

    def _on_theme_switch(self, ev):
        want = "dark" if ev.x > self._switch_half else "light"
        if want != self.resolve_theme():
            self.set_theme(want)

    def set_text_size(self, value):
        self.data["settings"]["ui_scale"] = value
        self._persist()
        self.apply_theme()
        # bigger text needs a wider window; grow it (up to the screen) so nothing is cut off
        k = value / 100
        w, h = self.winfo_width(), self.winfo_height()
        if w < round(1250 * k) or h < round(760 * k):
            nw, nh, x, y = fit_on_monitor(self, max(w, round(1250 * k)), max(h, round(760 * k)),
                                          self.winfo_x(), self.winfo_y())
            self.geometry(f"{nw}x{nh}+{x}+{y}")

    def set_freq_format(self, value):
        """Change how frequencies show: the readout, every tab and the details bar."""
        FREQ_FMT["value"] = value
        self.data["settings"]["freq_format"] = value
        self.freq_fmt_var.set(value)
        self._persist()
        for v in self.views:
            v["tree"].heading("freq", text=self._heading("freq"))
        self.refresh_all()
        self.lbl_freq.config(text=fmt_readout(self.rig_state.get("freq") if self.connected else 0))
        self._show_details()
        name = next(lbl for lbl, val in FREQ_FORMATS if val == value)
        self._set_status(f"Frequency display: {name.split('(')[0].strip()}")

    def sched_text(self, e):
        """The station's schedule with its times in the zone the user picked."""
        return convert(e["sched"], self.data["settings"].get("sched_tz", "local"))

    def set_sched_tz(self, value):
        """Show schedule times in the user's own zone, Eastern (as typed) or UTC."""
        self.data["settings"]["sched_tz"] = value
        self.sched_tz_var.set(value)
        self._persist()
        for v in self.views:
            v["tree"].heading("sched", text=self._heading("sched"))
        self.refresh_all()
        self._show_details()
        name = dict(SCHED_TARGETS)[value]
        self._set_status(f"Schedule times: {name} ({self._heading('sched').split('(')[1].rstrip(')')})")

    def cycle_freq_format(self):
        """Click the big readout: kHz <-> MHz."""
        order = [val for _, val in FREQ_FORMATS]
        self.set_freq_format(order[(order.index(FREQ_FMT["value"]) + 1) % len(order)])

    def toggle_theme(self):
        self.set_theme("light" if self.resolve_theme() == "dark" else "dark")

    def _style_tree(self, tree):
        p = self.pal
        # Tk gives priority to the tag created first, so the highlight goes first
        tree.tag_configure("onfreq", background=p["onfreq"])
        tree.tag_configure("shared", background=p["shared"])
        tree.tag_configure("outrange", foreground=p["outrange"])
        tree.tag_configure("fav", foreground=p["fg"])
        tree.tag_configure("odd", background=p["alt"])

    def apply_theme(self):
        name = self.resolve_theme()
        p = self.pal = THEMES[name]
        self._theme_name = name
        st = self.style
        st.theme_use("clam")
        k = self.data["settings"].get("ui_scale", 100) / 100

        def f(size, *style, face=look.UI_FONT):
            if face == look.UI_BOLD and look.BOLD_WEIGHT and "bold" not in style:
                style = (*style, "bold")  # no semibold font here: use bold instead
            return (face, max(7, round(size * k)), *style)
        ui, bold = f(10), f(10, face=look.UI_BOLD)
        st.configure(".", background=p["bg"], foreground=p["fg"], fieldbackground=p["field"],
                     bordercolor=p["border"], lightcolor=p["bg"], darkcolor=p["bg"],
                     troughcolor=p["bg"], selectbackground=p["select"],
                     selectforeground=p["selfg"], insertcolor=p["fg"], arrowcolor=p["fg"],
                     focuscolor=p["select"], font=ui)
        st.map(".", foreground=[("disabled", p["muted"])])
        # the "No stations match" note over an empty table
        st.configure("NoteTitle.TLabel", background=p["note_bg"], foreground=p["fg"],
                     font=f(12, face=look.UI_BOLD))
        st.configure("Note.TLabel", background=p["note_bg"], foreground=p["note_fg"], font=f(10))

        # buttons: bold, flat, roomy; coloured ones for the main actions
        st.configure("TButton", background=p["button"], foreground=p["fg"], font=bold,
                     padding=(12, 5), width=-4, relief="flat", borderwidth=1,
                     bordercolor=p["border"], lightcolor=p["button"], darkcolor=p["button"])
        st.map("TButton",
               background=[("disabled", p["bg"]), ("pressed", p["select"]), ("active", p["active"])],
               lightcolor=[("active", p["active"])], darkcolor=[("active", p["active"])],
               foreground=[("disabled", p["muted"]), ("pressed", p["selfg"])])
        for sty, bg_, fg_, act in (("Go", "go", "go_fg", "go_act"),
                                   ("Stop", "stop", "stop_fg", "stop_act"),
                                   ("Warn", "warn", "warn_fg", "warn_act"),
                                   ("Info", "info", "info_fg", "info_act"),
                                   ("AI", "ai", "ai_fg", "ai_act"),
                                   ("Clear", "clear", "clear_fg", "clear_act")):
            st.configure(f"{sty}.TButton", background=p[bg_], foreground=p[fg_],
                         bordercolor=p[bg_], lightcolor=p[bg_], darkcolor=p[bg_], font=bold)
            st.map(f"{sty}.TButton",
                   background=[("disabled", p["button"]), ("pressed", p[act]), ("active", p[act])],
                   lightcolor=[("active", p[act])], darkcolor=[("active", p[act])],
                   foreground=[("disabled", p["muted"])])
        st.configure("Hdr.TButton", background="#1f2530", foreground="#ffffff",
                     bordercolor="#2c3442", lightcolor="#1f2530", darkcolor="#1f2530")
        st.map("Hdr.TButton", background=[("active", "#2e3644")],
               lightcolor=[("active", "#2e3644")], darkcolor=[("active", "#2e3644")])

        st.configure("TCheckbutton", background=p["bg"], indicatorbackground=p["field"],
                     indicatorforeground=p["fg"])
        st.map("TCheckbutton", background=[("active", p["bg"])],
               indicatorbackground=[("selected", p["select"]), ("active", p["field"])],
               indicatorforeground=[("selected", p["selfg"])])
        for w in ("TEntry", "TCombobox", "TSpinbox"):
            st.configure(w, fieldbackground=p["input"], foreground=p["fg"], padding=4,
                         background=p["button"], insertcolor=p["fg"], font=ui,
                         bordercolor=p["input_border"], lightcolor=p["input"],
                         darkcolor=p["input"], arrowcolor=p["fg"])
            st.map(w, fieldbackground=[("readonly", p["input"]), ("disabled", p["bg"])],
                   foreground=[("readonly", p["fg"]), ("disabled", p["muted"])],
                   lightcolor=[("focus", p["input"])], darkcolor=[("focus", p["input"])],
                   selectbackground=[("readonly", "!focus", p["input"])],
                   selectforeground=[("readonly", "!focus", p["fg"])],
                   background=[("active", p["active"])],
                   bordercolor=[("focus", p["select"])])
        st.configure("Search.TEntry", padding=(5, 5, 26, 5))   # room for the ✕ inside
        if hasattr(self, "search_clear"):
            self.search_clear.configure(bg=p["input"], fg=p["muted"], font=bold)
        if hasattr(self, "home_chip"):
            self.home_chip.configure(bg=p["bg"])
            self._draw_home_chip()
        # every drop-down, here and in the Import / Edit windows: bold, easier to read
        self.option_add("*TCombobox.font", bold)
        self.option_add("*TCombobox*Listbox.font", bold)
        self._pill_font = tkfont.Font(font=f(9.5, face=look.UI_BOLD))
        self._restyle_band_pills()

        # station table
        st.configure("Treeview", background=p["field"], fieldbackground=p["field"],
                     foreground=p["fg"], rowheight=round(31 * k), font=f(10.5, face=look.UI_BOLD),
                     bordercolor=p["border"], borderwidth=0)
        st.map("Treeview", background=[("selected", p["select"])],
               foreground=[("selected", p["selfg"])])
        # each column heading is its own bordered cell, set apart from the rows below
        st.configure("Treeview.Heading", background=p["head"], foreground=p["head_fg"],
                     font=f(9, "bold"), relief="solid", padding=(4, 8), borderwidth=1,
                     bordercolor=p["head_border"], lightcolor=p["head"], darkcolor=p["head"])
        st.map("Treeview.Heading", background=[("active", p["active"])],
               lightcolor=[("active", p["active"])], darkcolor=[("active", p["active"])])

        # tabs are drawn as buttons; the notebook itself is just a borderless page holder
        st.layout("Bare.TNotebook.Tab", [])
        st.configure("Bare.TNotebook", background=p["bg"], borderwidth=0, tabmargins=0,
                     bordercolor=p["border"])
        st.configure("Tab.TButton", background=p["button"], foreground=p["fg"],
                     font=f(10.5, face=look.UI_BOLD), padding=(11, 6), width=-2,
                     bordercolor=p["border"], lightcolor=p["button"], darkcolor=p["button"])
        st.map("Tab.TButton", background=[("pressed", p["active"]), ("active", p["active"])],
               lightcolor=[("active", p["active"])], darkcolor=[("active", p["active"])])
        # "+ New tab": tab-button size, ATU Tune gold
        st.configure("TabAdd.TButton", background=p["warn"], foreground=p["warn_fg"],
                     font=f(10.5, face=look.UI_BOLD), padding=(11, 6), width=-2,
                     bordercolor=p["warn"], lightcolor=p["warn"], darkcolor=p["warn"])
        st.map("TabAdd.TButton", background=[("pressed", p["warn_act"]), ("active", p["warn_act"])],
               lightcolor=[("active", p["warn_act"])], darkcolor=[("active", p["warn_act"])])
        st.configure("TabSel.TButton", background=p["select"], foreground="#ffffff",
                     font=f(10.5, face=look.UI_BOLD), padding=(11, 6), width=-2,
                     bordercolor=p["select"], lightcolor=p["select"], darkcolor=p["select"])
        st.map("TabSel.TButton", background=[("active", "#3b7bff")],
               lightcolor=[("active", "#3b7bff")], darkcolor=[("active", "#3b7bff")])
        st.configure("TNotebook", background=p["bg"], bordercolor=p["border"],
                     tabmargins=(2, 4, 2, 0))
        st.configure("TNotebook.Tab", background=p["head"], foreground=p["muted"],
                     padding=(12, 6), font=f(10, face=look.UI_BOLD), bordercolor=p["border"])
        st.map("TNotebook.Tab", background=[("selected", p["select"]), ("active", p["active"])],
               foreground=[("selected", "#ffffff"), ("active", p["fg"])],
               lightcolor=[("selected", p["select"])])
        st.configure("Vertical.TScrollbar", background=p["button"], troughcolor=p["bg"],
                     arrowcolor=p["fg"], bordercolor=p["border"])
        st.map("Vertical.TScrollbar", background=[("active", p["active"])])

        # labels
        st.configure("Key.TLabel", font=f(10, face=look.UI_BOLD))
        # "List:" while a named list (not My List) is shown
        st.configure("Special.TLabel", foreground=p["accent"], font=f(10, face=look.UI_BOLD))
        st.configure("Muted.TLabel", foreground=p["muted"], font=f(9.5, face=look.UI_BOLD))
        st.configure("Accent.TLabel", foreground=p["accent"], font=f(11))
        st.configure("Big.TLabel", font=f(13, face=look.UI_BOLD))
        st.configure("Mode.TLabel", font=f(14, face=look.UI_BOLD))
        st.configure("Station.TLabel", foreground=p["accent"], font=f(14, face=look.UI_BOLD))
        st.configure("Shared.TLabel", background=p["shared"], foreground=p["fg"],
                     padding=(10, 3), font=f(9, face=look.UI_BOLD))
        st.configure("Details.TLabel", background=p["button"], foreground=p["fg"],
                     font=f(10.5, face=look.UI_BOLD))
        # Hotkeys box and the Keyboard shortcuts window
        # dark like the header bar in both themes: bright green keys, white text
        st.configure("Legend.TFrame", background=p["hdr"], relief="solid", borderwidth=1,
                     bordercolor=p["hdr_val"], lightcolor=p["hdr_val"], darkcolor=p["hdr_val"])
        st.configure("Legend.TLabel", background=p["hdr"], foreground=p["hdr_fg"],
                     font=f(10.5, face=look.UI_BOLD))
        st.configure("LegendKey.TLabel", background=p["hdr"], foreground=p["hdr_val"],
                     font=f(11, "bold", face=look.MONO))
        st.configure("LegendHead.TLabel", background=p["hdr"], foreground=p["hdr_fg"],
                     font=f(12.5, face=look.UI_BOLD))
        st.configure("Legend.TButton", padding=(8, 0), font=f(9, face=look.UI_BOLD))

        # dark header bar (same in both themes)
        st.configure("Hdr.TFrame", background=p["hdr"])
        if getattr(self, "logo_lbl", None):
            self.logo_lbl.configure(bg=p["hdr"])
        st.configure("HdrTitle.TLabel", background=p["hdr"], foreground=p["hdr_fg"],
                     font=f(20, "bold"))
        st.configure("HdrMono.TLabel", background=p["hdr"], foreground=p["hdr_key"],
                     font=f(12, "bold", face=look.MONO))
        st.configure("HdrVal.TLabel", background=p["hdr"], foreground=p["hdr_val"],
                     font=f(12, "bold", face=look.MONO))
        st.configure("HdrBad.TLabel", background=p["hdr"], foreground=p["bad"],
                     font=f(12, "bold", face=look.MONO))
        self.lbl_freq.configure(font=(look.MONO, round(26 * k), "bold"))

        # classic Tk pieces (option database covers dialogs and dropdown lists made later)
        for pat, val in (("*Background", p["bg"]), ("*Foreground", p["fg"]),
                         ("*Entry.Background", p["input"]), ("*insertBackground", p["fg"]),
                         ("*selectBackground", p["select"]), ("*selectForeground", p["selfg"]),
                         ("*TCombobox*Listbox.background", p["input"]),
                         ("*TCombobox*Listbox.foreground", p["fg"]),
                         ("*TCombobox*Listbox.selectBackground", p["select"]),
                         ("*TCombobox*Listbox.selectForeground", p["selfg"])):
            self.option_add(pat, val)
        self.configure(bg=p["bg"])
        self.dot.configure(bg=p["hdr"])
        if self.connected is None:
            self.dot.itemconfig(self.dot_id, fill=p["idle"])
        else:
            self.dot.itemconfig(self.dot_id, fill=p["ok"] if self.connected else p["bad"])
        self.lbl_freq.configure(bg=p["freq_bg"], fg=p["freq_fg"],
                                highlightbackground=p["border"], highlightcolor=p["border"])
        for m in self.menus:
            try:
                m.configure(bg=p["field"], fg=p["fg"], activebackground=p["select"],
                            activeforeground=p["selfg"], selectcolor=p["fg"])
            except tk.TclError:
                pass
        for cb in (self.list_cb, self.reach_cb, self.sort_cb):
            try:
                pd = self.tk.call("ttk::combobox::PopdownWindow", cb)
                self.tk.call(f"{pd}.f.l", "configure", "-font", bold, "-background", p["input"],
                             "-foreground", p["fg"], "-selectbackground", p["select"],
                             "-selectforeground", p["selfg"])
            except tk.TclError:
                pass
        for v in self.views:
            self._style_tree(v["tree"])
            for col in ALL_COLS:
                v["tree"].column(col, width=round(COLDEFS[col][1] * k))
        for w in (self.list_cb, self.reach_cb, self.sort_cb):
            w.configure(font=bold)      # bold: the plain font looked faint on Windows
        self.search_entry.configure(font=ui)
        self._draw_theme_switch()
        if hasattr(self, "size_var"):
            self.size_var.set(self.data["settings"].get("ui_scale", 100))
        set_titlebar_dark(self, name == "dark")
