"""Starts the real window against a pretend flrig and clicks through the basics.
Needs a screen (on Linux servers run it with:  xvfb-run python -m unittest tests.test_gui)."""

import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)

try:
    import tkinter as tk
    tk.Tk().destroy()
    HAVE_SCREEN = True
except Exception:  # no display (e.g. a server without xvfb)
    HAVE_SCREEN = False


@unittest.skipUnless(HAVE_SCREEN, "needs a screen")
class MainWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import fake_flrig
        cls.rig = fake_flrig
        cls.server = fake_flrig.start(port=12399)
        from tkinter import messagebox, simpledialog
        messagebox.showinfo = lambda *a, **k: None
        messagebox.askyesno = lambda *a, **k: True
        simpledialog.askstring = lambda *a, **k: None   # skip the first-start location question
        from flrig_emcomm import stations
        cls.stations = stations
        cls.tmp = tempfile.TemporaryDirectory()
        cls.old_file = stations.DATA_FILE
        stations.DATA_FILE = os.path.join(cls.tmp.name, "flrig_stations.json")
        data = stations.default_data()
        data["settings"]["port"] = 12399
        data["settings"]["shortcut_asked"] = True
        data["settings"]["home_asked"] = True
        stations.save_data(data)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.stations.DATA_FILE = cls.old_file
        cls.tmp.cleanup()

    def pump(self, app, ms):
        app.after(ms, app.quit)
        app.mainloop()

    def test_basics(self):
        from flrig_emcomm.app import App
        from flrig_emcomm.entry_dialog import EntryDialog
        app = App()
        try:
            self.pump(app, 2500)                                  # let it find the rig
            self.assertTrue(app.connected)
            self.assertIn("7115 kHz", app.lbl_freq.cget("text"))

            # tune: pick WWV 10 MHz on the Weather & Time tab
            vi = next(i for i, v in enumerate(app.views) if v["label"] == "Weather & Time")
            app.go_to_view(vi)
            tree = app.cur_tree()
            row = next(i for i in tree.get_children() if app.by_id[i][1]["freq_hz"] == 10_000_000)
            tree.selection_set(row)
            tree.focus(row)
            app.tune_selected()
            self.pump(app, 1500)
            self.assertEqual(self.rig.state["vfo"], "10000000")
            self.assertEqual(self.rig.state["mode"], "AM")

            # favorite and reliable marks
            e = app.by_id[row][1]
            fav, rel = e["fav"], e["rel"]
            app.toggle_fav([row])
            app.toggle_rel([row])
            self.assertEqual((e["fav"], e["rel"]), (not fav, not rel))

            # clone with a new frequency
            def fill():
                d = [w for w in app.winfo_children() if isinstance(w, EntryDialog)][0]
                d.v_freq.set("15000")
                d._ok()
            app.after(500, fill)
            app.clone_selected(row)
            self.assertTrue(any(x["freq_hz"] == 15_000_000 and x["name"] == e["name"]
                                for _, x in app.by_id.values()))

            # frequency display formats
            app.cycle_freq_format()
            self.assertEqual(app.cur_tree().heading("freq")["text"].split()[1], "(MHz)")
            app.set_freq_format("khz")

            # Clear Search: counts the filters, then one click clears them all
            self.assertEqual(str(app.clear_btn.cget("state")), "disabled")
            app.search_var.set("wwv")
            app.reach_var.set("Within 100 mi")
            app.pick_band("40m")
            self.assertEqual(app.filter_count(), 3)
            self.assertIn("(3)", app.clear_btn.cget("text"))
            self.assertEqual(app.clear_btn.cget("style"), "Clear.TButton")
            app.clear_filters()
            self.assertEqual((app.search_var.get(), app.reach_var.get(), app.band_var.get()),
                             ("", "Any reach", "All bands"))
            self.assertEqual(str(app.clear_btn.cget("state")), "disabled")
            self.assertEqual(app.clear_btn.cget("text"), "\u2715 Clear Search")
        finally:
            app.on_close()
        # everything was saved
        loaded, _ = self.stations.load_data()
        self.assertTrue(any(x["freq_hz"] == 15_000_000 for t in loaded["tabs"] for x in t["entries"]))

    def test_empty_note(self):
        """An empty table says why (search, no Reach set, no location) and offers Clear Search."""
        from flrig_emcomm.app import App
        app = App()
        try:
            self.pump(app, 300)
            app.go_to_view(1)                       # All Stations
            v = app.views[1]
            self.pump(app, 200)
            self.assertFalse(v["note"].winfo_ismapped())
            app.search_var.set("zzzz")
            self.pump(app, 300)
            self.assertTrue(v["note"].winfo_ismapped())
            self.assertIn('matches "zzzz"', v["note_text"].cget("text"))
            self.assertTrue(v["note_btn"].winfo_ismapped())
            app.clear_filters()
            self.pump(app, 300)
            self.assertFalse(v["note"].winfo_ismapped())
            # a list with no Reach and no locations, like an imported ARRL net list
            for t in app.data["tabs"]:
                for e in t["entries"]:
                    e["scope"], e["lat"], e["lon"] = "", None, None
            app.reach_var.set("National")
            app.refresh_all()
            self.pump(app, 300)
            self.assertIn("Reach only finds stations that have a Reach set",
                          v["note_text"].cget("text"))
            app.reach_var.set("Within 100 mi")
            app.refresh_all()
            self.pump(app, 300)
            self.assertIn("needs a location", v["note_text"].cget("text"))
            v["note_btn"].invoke()                  # Clear Search on the note
            self.pump(app, 300)
            self.assertEqual(app.reach_var.get(), "Any reach")
            self.assertFalse(v["note"].winfo_ismapped())
        finally:
            app.on_close()

    def test_busy_flrig(self):
        """A slow flrig (busy with another program) doesn't flicker 'not connected':
        two missed readings are ignored, the third shows it, and it comes back by itself."""
        from flrig_emcomm.app import App
        app = App()
        real = app.rig.status
        fail = {"n": 0}

        def flaky():
            if fail["n"] > 0:
                fail["n"] -= 1
                raise TimeoutError("timed out")
            return real()
        try:
            self.pump(app, 2500)
            self.assertTrue(app.connected)
            app.rig.status = flaky
            fail["n"] = 2
            self.pump(app, 3500)                 # two misses, then a good reading
            self.assertEqual(fail["n"], 0)
            self.assertTrue(app.connected)
            fail["n"] = 3
            self.pump(app, 3300)                 # three misses in a row
            self.assertFalse(app.connected)
            self.pump(app, 1500)                 # flrig answers again
            self.assertTrue(app.connected)
        finally:
            app.rig.status = real
            app.on_close()

    def test_import_export_windows(self):
        """Import / Export: export CSV and Excel, read them back. AI Import: the prompt
        names the grid square, Check list swaps to the check screen and Back returns."""
        from tkinter import filedialog
        from flrig_emcomm.app import App
        from flrig_emcomm.import_dialog import ImportDialog
        app = App()
        saved = filedialog.asksaveasfilename, filedialog.askopenfilename
        try:
            self.pump(app, 300)
            n_all = sum(len(t["entries"]) for t in app.data["tabs"])
            vi = next(i for i, v in enumerate(app.views) if v["label"] == "Weather & Time")
            app.go_to_view(vi)
            n_tab = len(app.data["tabs"][app.views[vi]["tab"]]["entries"])

            # Export tab: whole list as CSV, just this tab as Excel
            d = ImportDialog(app, start="export")
            self.assertEqual(d.nb.index(d.nb.select()), 1)
            self.assertEqual(d.xname_lbl.cget("text"), "Flrig_EMCOMM_My_List.csv")
            csv_path = os.path.join(self.tmp.name, "out.csv")
            xlsx_path = os.path.join(self.tmp.name, "out.xlsx")
            filedialog.asksaveasfilename = lambda **k: csv_path
            d.do_export()
            d.v_xwhat.set("tab")
            d.v_xfmt.set("xlsx")
            d._export_refresh()
            self.assertEqual(d.xname_lbl.cget("text"), "Flrig_EMCOMM_My_List_Weather_Time.xlsx")
            filedialog.asksaveasfilename = lambda **k: xlsx_path
            d.do_export()

            # Import tab: both files read back as stations that are already in the list
            for path, n in ((csv_path, n_all), (xlsx_path, n_tab)):
                filedialog.askopenfilename = lambda **k: path
                d.open_file()
                good = [r for r in d.rows if not r["error"]]
                self.assertEqual(len(good), n)
                self.assertIn(f"{n} stations found", d.file_lbl.cget("text"))
            self.assertEqual(d.tree.cget("displaycolumns"),
                             ("use", "freq", "mode", "band", "name", "dest", "status"))

            # the ☑ header ticks every row, then unticks them all
            d._check_all()
            self.assertTrue(all(r["use"] for r in d.rows if not r["error"]))
            d._check_all()
            self.assertFalse(any(r["use"] for r in d.rows))
            # header click sorts, a second click reverses
            d.sort_by("freq")
            hz = [d.rows[int(i)]["freq_hz"] for i in d.tree.get_children()]
            self.assertEqual(hz, sorted(hz))
            self.assertTrue(d.tree.heading("freq")["text"].endswith("▲"))
            d.sort_by("freq")
            self.assertEqual([d.rows[int(i)]["freq_hz"] for i in d.tree.get_children()],
                             sorted(hz, reverse=True))
            # + New tab… asks for a name; a tab that doesn't exist yet is marked
            from tkinter import simpledialog
            from flrig_emcomm.import_dialog import NEW_TAB
            ask = simpledialog.askstring
            simpledialog.askstring = lambda *a, **k: "Fldigi Decode"
            try:
                d.v_tab.set(NEW_TAB)
                d._pick_tab()
            finally:
                simpledialog.askstring = ask
            self.assertEqual(d.v_tab.get(), "Fldigi Decode")
            first = d.tree.get_children()[0]
            self.assertTrue(d.tree.set(first, "dest").endswith("(new tab)"))
            self.assertEqual(d.tree["columns"][-1], "status")
            d.close()

            # AI Import: own location in the prompt, Check list and Back
            st = app.data["settings"]
            st["home_lat"], st["home_lon"], st["home_label"] = 35.78, -78.64, "Base Camp"
            a = ImportDialog(app, mode="ai")
            a.v_preset.set("AM Broadcast")
            a.load_preset()
            self.assertIn("grid square FM05 (Base Camp)", a.v_topic.get())
            a.txt.insert("1.0", "Frequency,Mode,Name\n7268 kHz,LSB,Waterway Net\n")
            a.check()
            self.pump(app, 100)
            self.assertFalse(a.ask.winfo_ismapped())
            self.assertTrue(a.review.winfo_ismapped())
            self.assertEqual(len(a.rows), 1)
            a.back()
            self.pump(app, 100)
            self.assertTrue(a.ask.winfo_ismapped())
            a.close()
        finally:
            filedialog.asksaveasfilename, filedialog.askopenfilename = saved
            app.on_close()


if __name__ == "__main__":
    unittest.main()
