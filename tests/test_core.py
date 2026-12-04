"""Tests for the parts that don't need a window: frequencies, locations, the import
reader, and loading / upgrading station lists.   Run:  python -m unittest -v"""

import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # fake_flrig

from flrig_emcomm import freq, geo, importer, stations  # noqa: E402


class Frequencies(unittest.TestCase):
    def test_typing(self):
        p = freq.parse_freq_to_hz
        self.assertEqual(p("7268"), 7_268_000)        # whole number = kHz
        self.assertEqual(p("680"), 680_000)
        self.assertEqual(p("7.268"), 7_268_000)       # under 100 = MHz
        self.assertEqual(p("101.5"), 101_500_000)     # 100-999 with a decimal = MHz
        self.assertEqual(p("14.074 MHz"), 14_074_000)
        self.assertEqual(p("7268 kHz"), 7_268_000)
        with self.assertRaises(ValueError):
            p("abc")

    def test_bands(self):
        self.assertEqual(freq.band_of(7_268_000), "40m")
        self.assertEqual(freq.band_of(680_000), "MW BC")
        self.assertEqual(freq.band_of(146_520_000), "2m")

    def test_display_formats(self):
        try:
            freq.FREQ_FMT["value"] = "khz"
            self.assertEqual(freq.fmt_disp(7_153_000), "7153")
            self.assertEqual(freq.fmt_disp(10_100_800), "10100.8")
            self.assertEqual(freq.fmt_readout(7_153_000), "7153 kHz")
            self.assertEqual(freq.fmt_readout(14_467_250), "14467.25 kHz")
            self.assertEqual(freq.fmt_disp(146_520_000), "146.52 MHz")
            freq.FREQ_FMT["value"] = "mhz"
            self.assertEqual(freq.fmt_disp(7_153_000), "7.153.000")
            self.assertEqual(freq.fmt_readout(7_153_000), "7.153.000 MHz")
            self.assertEqual(freq.fmt_readout(0), "--.---.--- MHz")
            freq.FREQ_FMT["value"] = "rig"          # old setting name, same look
            self.assertEqual(freq.fmt_disp(7_115_000), "7.115.000")
            # typing the rig style back in reads it as MHz
            self.assertEqual(freq.parse_freq_to_hz("7.153.000"), 7_153_000)
            self.assertEqual(freq.parse_freq_to_hz("14.467.250 MHz"), 14_467_250)
        finally:
            freq.FREQ_FMT["value"] = "khz"

    def test_bandwidth(self):
        self.assertIsNone(freq.parse_bw(""))
        self.assertEqual(freq.parse_bw("3000 Hz"), 3000)


class Locations(unittest.TestCase):
    def test_grid_square(self):
        lat, lon = geo.parse_location("FM05")
        self.assertAlmostEqual(lat, 35.5, places=1)
        self.assertAlmostEqual(lon, -79.0, places=1)

    def test_lat_lon_and_distance(self):
        a = geo.parse_location("35.78, -78.64")
        b = (40.68, -105.04)                          # WWV
        miles = geo.miles_between(a[0], a[1], b[0], b[1])
        self.assertTrue(1400 < miles < 1550, miles)


class ImportReader(unittest.TestCase):
    def test_ai_reply_with_chatter_and_code_block(self):
        reply = ("Here you go:\n```csv\n"
                 "name,frequency,mode,bw,schedule,comment,location,lat,lon,scope\n"
                 'WPTF 680,680 kHz,AM,6000,24/7,News/talk,"Raleigh, NC",35.78,-78.64,Local\n'
                 "WWV,10 MHz,AM,6000,24/7,Time,Fort Collins CO,40.68,-105.04,National\n```\nEnjoy!")
        rows, err = importer.parse_station_table(reply)
        self.assertFalse(err)
        self.assertEqual([(r["name"], r["freq_hz"]) for r in rows],
                         [("WPTF 680", 680_000), ("WWV", 10_000_000)])
        self.assertEqual(rows[0]["location"], "Raleigh, NC")

    def test_export_format_round_trip(self):
        text = ("tab,frequency_khz,mode,bw,name,schedule,comment,favorite,uses,also_on,"
                "location,lat,lon,scope,reliable\n"
                "Nets-D,7115.000,USB-D,3000,MAGNET MR04,Thu 9:00 PM,Contestia,yes,,,,,,National,yes\n")
        rows, err = importer.parse_station_table(text)
        self.assertFalse(err)
        r = rows[0]
        self.assertEqual((r["tab"], r["freq_hz"], r["fav"], r["rel"]), ("Nets-D", 7_115_000, True, True))

    def test_same_station(self):
        self.assertTrue(importer.same_station("WWV", "WWV Colorado"))
        self.assertFalse(importer.same_station("WWV", "CHU"))

    def test_prompt_matches_request(self):
        am = importer.build_ai_prompt("local AM radio stations within 50 miles of Raleigh, NC")
        self.assertIn("530-1700 kHz", am)
        self.assertNotIn("88-108 MHz", am)


class StationLists(unittest.TestCase):
    def test_starter_list(self):
        d = stations.default_data()
        self.assertEqual(d["version"], 9)
        names = [t["name"] for t in d["tabs"]]
        self.assertIn("Nets-V", names)
        self.assertIn("Nets-D", names)
        ids = [e["id"] for t in d["tabs"] for e in t["entries"]]
        self.assertEqual(len(ids), len(set(ids)))           # every station has its own id
        self.assertTrue(all(e["scope"] for t in d["tabs"] for e in t["entries"]
                            if e["name"] != "My flrig memory"))

    def test_upgrade_old_list(self):
        """A version-7 list with one 'Nets' tab is split into voice and digital nets."""
        old = {"version": 7, "settings": {"sorts": {"Nets": ["Frequency", False]}},
               "tabs": [{"name": "Nets", "id": "n1", "entries": [
                   {"id": "a", "freq_hz": 7_115_000, "mode": "USB-D", "name": "MAGNET MR04"},
                   {"id": "b", "freq_hz": 3_923_000, "mode": "LSB", "name": "Tar Heel Net"},
                   {"id": "c", "freq_hz": 144_500_000, "mode": "FM", "name": "AmRRON Local",
                    "comment": "MFSK32 (FLDIGI)"}]}]}
        data = copy.deepcopy(old)
        notes = stations.upgrade_data(data)
        self.assertEqual(data["version"], 10)
        tabs = {t["name"]: [e["name"] for e in t["entries"]] for t in data["tabs"]}
        self.assertEqual(tabs["Nets-V"], ["Tar Heel Net"])
        self.assertEqual(tabs["Nets-D"], ["MAGNET MR04", "AmRRON Local"])
        self.assertIn("Nets-V", data["settings"]["sorts"])
        self.assertTrue(notes)

    def test_save_and_load(self):
        import tempfile
        d = stations.default_data()
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "flrig_stations.json")
            old_path, stations.DATA_FILE = stations.DATA_FILE, path
            try:
                stations.save_data(d)
                loaded, warn = stations.load_data()
            finally:
                stations.DATA_FILE = old_path
        self.assertIsNone(warn)
        def entries(data):
            return json.dumps([t["entries"] for t in data["tabs"]], sort_keys=True)
        self.assertEqual(entries(loaded), entries(d))


if __name__ == "__main__":
    unittest.main()


class LinuxListMove(unittest.TestCase):
    """1.19: on Linux the list lives in ~/.local/share/flrig-emcomm. On first start it is
    copied (not moved) from where an older version kept it, and never overwritten."""

    def test_copied_once(self):
        import tempfile
        from flrig_emcomm import paths
        with tempfile.TemporaryDirectory() as tmp:
            old_dir = os.path.join(tmp, "Applications", "Flrig EMCOMM")
            new_dir = os.path.join(tmp, "share", "flrig-emcomm")
            os.makedirs(old_dir)
            with open(os.path.join(old_dir, "flrig_stations.json"), "w") as f:
                f.write("old")
            saved = (paths.LINUX, paths.DATA_DIR, paths.DATA_FILE, paths.OLD_LIST_DIRS)
            try:
                paths.LINUX, paths.DATA_DIR = True, new_dir
                paths.DATA_FILE = os.path.join(new_dir, "flrig_stations.json")
                paths.OLD_LIST_DIRS = [os.path.join(tmp, "nothing"), old_dir]
                self.assertEqual(paths.bring_over_old_list(), old_dir)
                with open(paths.DATA_FILE) as f:
                    self.assertEqual(f.read(), "old")
                self.assertTrue(os.path.exists(os.path.join(old_dir, "flrig_stations.json")))
                with open(paths.DATA_FILE, "w") as f:
                    f.write("new")
                self.assertIsNone(paths.bring_over_old_list())   # never overwrites
                with open(paths.DATA_FILE) as f:
                    self.assertEqual(f.read(), "new")
            finally:
                paths.LINUX, paths.DATA_DIR, paths.DATA_FILE, paths.OLD_LIST_DIRS = saved


class ImportDecisions(unittest.TestCase):
    """What Import does with each row (importer.classify_rows) and the message after."""

    def rows(self, text):
        rows, err = importer.parse_station_table(text)
        self.assertIsNone(err)
        return rows

    def test_classify(self):
        have = [{"id": "a", "freq_hz": 10_000_000, "name": "WWV", "mode": "AM",
                 "location": "", "comment": "Time", "sched": "", "scope": "", "bw": None,
                 "lat": None, "lon": None},
                {"id": "b", "freq_hz": 5_000_000, "name": "WWV", "mode": "AM", "location": "",
                 "comment": "", "sched": "", "scope": "", "bw": None, "lat": None, "lon": None}]
        rows = self.rows("name,freq_khz,mode,comment,location\n"
                         "WWV,10000,AM,Time,\n"                       # nothing new
                         "WWV Colorado,5000,AM,,Fort Collins CO\n"   # fills a blank
                         "New One,7268,LSB,,\n"                      # new
                         "New One,7268,LSB,,\n"                      # twice in the file
                         "Too High,99000000,FM,,\n"                  # outside the rig
                         "Broken,abc,AM,,\n")
        importer.classify_rows(rows, have, 30_000, 60_000_000)
        st = [r["status"] for r in rows]
        self.assertEqual(st[0], "Already in your list")
        self.assertEqual(st[1], "Update (WWV): adds location")
        self.assertTrue(rows[1]["use"])
        self.assertEqual(rows[1]["update"], "b")
        self.assertEqual(st[2], "New")
        self.assertEqual(st[3], "Listed twice in this file")
        self.assertIn("outside rig range", st[4])
        self.assertFalse(rows[5]["use"])
        self.assertTrue(st[5].startswith("⚠"))

    def test_replacing_needs_a_tick(self):
        have = [{"id": "a", "freq_hz": 10_000_000, "name": "WWV", "mode": "AM",
                 "location": "Boulder", "comment": "", "sched": "", "scope": "", "bw": None,
                 "lat": None, "lon": None}]
        rows = self.rows("name,freq_khz,mode,location\nWWV,10000,AM,Fort Collins CO\n")
        importer.classify_rows(rows, have, 30_000, 60_000_000)
        self.assertFalse(rows[0]["use"])
        self.assertEqual(rows[0]["status"], "Update: changes location")

    def test_message(self):
        self.assertEqual(importer.import_message(3, {"AM": 2, "CW": 1}, 1),
                         "Imported 3 new stations: 2 into AM, 1 into CW; updated 1 existing station.")
        self.assertEqual(importer.import_message(0, {}, 2), "Updated 2 existing stations.")


class NamedLists(unittest.TestCase):
    """v10: named lists beside My List, and moving stations into My List."""

    def test_move_entries(self):
        normal = [{"name": "CW", "id": "n1", "entries": [
            stations.normalize_entry({"freq_hz": 7_046_000, "name": "Century Club"})]}]
        nets_v = {"name": "Nets-V", "id": "s1", "entries": [
            stations.normalize_entry({"id": "a", "freq_hz": 3_905_000, "name": "Net A"}),
            stations.normalize_entry({"id": "b", "freq_hz": 7_200_000, "name": "Net B"})]}
        cw = {"name": "cw", "id": "s2", "entries": [
            stations.normalize_entry({"id": "c", "freq_hz": 7_046_000, "name": "century club"}),
            stations.normalize_entry({"id": "d", "freq_hz": 7_050_000, "name": "Net D",
                                      "also": ["s1"]})]}
        special = [nets_v, cw]
        moved, already = stations.move_entries(special, {"a", "c", "d"}, normal)
        self.assertEqual(moved, {"Nets-V": 1, "CW": 1})
        self.assertEqual(already, 1)                       # c: already in My List
        self.assertEqual([e["id"] for e in nets_v["entries"]], ["b"])
        self.assertEqual([e["id"] for e in cw["entries"]], ["c"])   # left where it was
        self.assertEqual([t["name"] for t in normal], ["CW", "Nets-V"])  # Nets-V made
        moved_d = next(e for e in normal[0]["entries"] if e["id"] == "d")
        self.assertEqual(moved_d["also"], [])              # links to the old list dropped

    def test_old_file_gets_lists(self):
        d = stations.default_data()
        del d["special_lists"]
        d["version"] = 9
        stations.upgrade_data(d)
        self.assertEqual(d["special_lists"], [])
        self.assertEqual(d["version"], 10)


class ScheduleTimes(unittest.TestCase):
    """schedtime.convert: schedules typed in Eastern, shown in the viewer's zone."""

    def setUp(self):
        from datetime import date
        from flrig_emcomm import schedtime
        self.c = schedtime.convert
        self.winter, self.summer = date(2026, 11, 30), date(2026, 7, 15)

    def test_utc_and_days_move(self):
        self.assertEqual(self.c("Mon, Wed, Fri 10:00 PM EDT / 9:00 PM EST", "utc", self.winter),
                         "Tue, Thu, Sat 02:00 UTC")
        self.assertEqual(self.c("Thu, Sat 11:00 PM EDT / 10:00 PM EST", "utc", self.summer),
                         "Fri, Sun 03:00 UTC")
        self.assertEqual(self.c("Weekdays 8:30 pm", "utc", self.winter), "Tue–Sat 01:30 UTC")

    def test_eastern_and_zones(self):
        self.assertEqual(self.c("0300 UTC Tue", "eastern", self.summer), "23:00 EDT Mon")
        self.assertEqual(self.c("Sunday 2200Z", "eastern", self.winter), "Sunday 17:00 EST")
        self.assertEqual(self.c("Wed 21:00 CT", "eastern", self.winter), "Wed 22:00 EST")

    def test_ish_and_untouched(self):
        self.assertEqual(self.c("9 PM-ish", "eastern", self.winter), "9:00 PM EST")
        self.assertEqual(self.c("9 ish", "utc", self.winter), "14:00 UTC")
        for text in ("24/7", "When needed", "Continuous", "Night, when activated", ""):
            self.assertEqual(self.c(text, "utc", self.winter), text)
        self.assertEqual(self.c("7.268 MHz after 9 PM", "utc", self.winter),
                         "7.268 MHz after 02:00 UTC")

    def test_daylight_dates(self):
        from datetime import date
        from flrig_emcomm.schedtime import us_daylight
        self.assertFalse(us_daylight(date(2026, 3, 7)))
        self.assertTrue(us_daylight(date(2026, 3, 8)))     # 2nd Sunday of March 2026
        self.assertTrue(us_daylight(date(2026, 10, 31)))
        self.assertFalse(us_daylight(date(2026, 11, 1)))   # 1st Sunday of November 2026


class SpreadsheetImport(unittest.TestCase):
    """Import reads .xlsx files (first sheet) and turns net kinds into radio modes."""

    def make_xlsx(self, path):
        import zipfile
        ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
        rel = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("xl/workbook.xml", f'<workbook {ns} {rel}><sheets>'
                       '<sheet name="Nets" sheetId="1" r:id="rId1"/></sheets></workbook>')
            z.writestr("xl/_rels/workbook.xml.rels",
                       '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                       'relationships"><Relationship Id="rId1" Target="worksheets/sheet1.xml" '
                       'Type="x"/></Relationships>')
            z.writestr("xl/sharedStrings.xml", f'<sst {ns}><si><t>Net Name</t></si>'
                       '<si><t>Frequency (MHz)</t></si><si><t>Mode</t></si><si><t>Time</t></si>'
                       '<si><t>Test Net</t></si><si><t>Voice</t></si></sst>')
            z.writestr("xl/styles.xml", f'<styleSheet {ns}><cellXfs count="2"><xf numFmtId="0"/>'
                       '<xf numFmtId="20"/></cellXfs></styleSheet>')
            z.writestr("xl/worksheets/sheet1.xml", f'<worksheet {ns}><sheetData>'
                       '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
                       '<c r="C1" t="s"><v>2</v></c><c r="D1" t="s"><v>3</v></c></row>'
                       '<row r="2"><c r="A2" t="s"><v>4</v></c><c r="B2"><v>3.905</v></c>'
                       '<c r="C2" t="s"><v>5</v></c><c r="D2" s="1"><v>0.875</v></c></row>'
                       '</sheetData></worksheet>')

    def test_xlsx_to_rows(self):
        import tempfile
        from flrig_emcomm.xlsxread import xlsx_to_csv
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "nets.xlsx")
            self.make_xlsx(p)
            text = xlsx_to_csv(p)
        self.assertEqual(text.splitlines()[1], "Test Net,3.905,Voice,21:00")
        rows, err = importer.parse_station_table(text)
        self.assertIsNone(err)
        self.assertEqual((rows[0]["name"], rows[0]["freq_hz"], rows[0]["mode"], rows[0]["sched"]),
                         ("Test Net", 3_905_000, "LSB", "21:00"))

    def test_mode_words(self):
        g = importer._guess_mode
        self.assertEqual(g("VOICE", 14_300_000), "USB")
        self.assertEqual(g("DATA", 7_078_000), "USB-D")
        self.assertEqual(g("JS8CALL", 7_078_000), "USB-D")
        self.assertEqual(g("RTTY", 14_080_000), "RTTY")       # a real rig mode stays
        self.assertEqual(g("CW (SLOW)", 7_046_000), "CW")

    def test_category_is_not_a_tab(self):
        rows, _ = importer.parse_station_table("name,freq_khz,category\nX Net,3570,EMCOMM\n")
        self.assertEqual(rows[0]["tab"], "")
        self.assertIn("EMCOMM", rows[0]["comment"])


class ScheduleRangesAndOrder(unittest.TestCase):
    """Time ranges, plural day names, and sorting schedules in time order."""

    def setUp(self):
        from datetime import date
        from flrig_emcomm import schedtime
        self.s, self.winter = schedtime, date(2026, 11, 30)

    def test_ranges(self):
        c = self.s.convert
        self.assertEqual(c("Thu 10:00–10:30 PM ET", "eastern", self.winter), "Thu 10:00–10:30 PM EST")
        self.assertEqual(c("Thu 10:00–10:30 PM ET", "utc", self.winter), "Fri 03:00–03:30 UTC")
        self.assertEqual(c("0200–0230Z Fri", "utc", self.winter), "02:00–02:30 UTC Fri")
        self.assertEqual(c("Daily, 13:30–14:00 UTC", "eastern", self.winter), "Daily, 08:30–09:00 EST")

    def test_plural_days_and_local(self):
        c = self.s.convert
        self.assertEqual(c("Thursdays, 23:30 ET", "utc", self.winter), "Fridays, 04:30 UTC")
        self.assertEqual(c("Tuesdays, 19:30 Local (ET)", "eastern", self.winter),
                         "Tuesdays, 19:30 EST (ET)")

    def test_time_order(self):
        texts = ["Fri 10:00 PM EST", "Mon 9:00 PM EST", "1st & 3rd Tue 8:00 PM EST", "Ongoing",
                 "Thu 9:00-9:30 PM EST", "Daily 7:00 AM", "Tue 9:00 PM EST", "Sun 6:00 PM"]
        got = sorted(texts, key=lambda t: self.s.sort_key(t, "eastern", self.winter))
        self.assertEqual(got, ["Daily 7:00 AM", "Mon 9:00 PM EST", "1st & 3rd Tue 8:00 PM EST",
                               "Tue 9:00 PM EST", "Thu 9:00-9:30 PM EST", "Fri 10:00 PM EST",
                               "Sun 6:00 PM", "Ongoing"])


class HomeAndPortable(unittest.TestCase):
    """homeloc: home location, going portable, back home, recent places."""

    def test_grid(self):
        from flrig_emcomm.geo import latlon_to_grid, parse_location
        self.assertEqual(latlon_to_grid(35.7796, -78.6382), "FM05")
        self.assertEqual(latlon_to_grid(40.76, -111.89), "DN40")     # Salt Lake City
        self.assertEqual(latlon_to_grid(38.57, -109.55), "DM58")     # Moab
        self.assertEqual(latlon_to_grid(39.8283, -98.5795), "EM09")  # Lebanon, KS (default)
        lat, lon = parse_location("FM05")
        self.assertEqual(latlon_to_grid(lat, lon), "FM05")           # round trip

    def test_portable_and_back(self):
        from flrig_emcomm import homeloc
        st = stations.default_settings()
        homeloc.ensure(st)
        self.assertFalse(st["home_set"])
        self.assertTrue(homeloc.default_is_in_use(st))
        self.assertTrue(homeloc.chip_text(st).startswith("Home (not set): EM09"))
        homeloc.use_location(st, 35.7796, -78.6382, "Raleigh, NC", make_home=True)
        self.assertEqual(homeloc.chip_text(st), "Home: FM05 · Raleigh, NC")
        self.assertFalse(homeloc.is_portable(st))
        homeloc.use_location(st, 38.57, -109.55, "Moab, UT")          # just while portable
        self.assertTrue(homeloc.is_portable(st))
        self.assertEqual(homeloc.chip_text(st), "Portable: DM58 · Moab, UT")
        self.assertEqual(st["saved_home"]["label"], "Raleigh, NC")   # home kept
        homeloc.back_home(st)
        self.assertEqual(homeloc.chip_text(st), "Home: FM05 · Raleigh, NC")
        self.assertEqual([p["label"] for p in st["recent_places"]], ["Moab, UT", "Raleigh, NC"])

    def test_old_list_counts_as_set(self):
        import json
        import tempfile
        d = stations.default_data()
        d["settings"]["home_asked"] = True
        del d["settings"]["home_set"]
        del d["settings"]["saved_home"]
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "l.json")
            with open(path, "w") as f:
                json.dump(d, f)
            old = stations.DATA_FILE
            stations.DATA_FILE = path
            try:
                data, _ = stations.load_data()
            finally:
                stations.DATA_FILE = old
        self.assertTrue(data["settings"]["home_set"])                # no reminder for existing users
        self.assertEqual(data["settings"]["saved_home"]["label"], data["settings"]["home_label"])


class RigModeNames(unittest.TestCase):
    """A station's mode is sent under the connected rig's own name (FT-891 field report,
    2026-12-04: USB-D stations stayed in USB)."""

    def test_names(self):
        from flrig_emcomm.rig import rig_mode
        from fake_flrig import FT891_MODES, IC7300_MODES
        for saved, ft in (("USB-D", "DATA-U"), ("LSB-D", "DATA-L"), ("FM-D", "DATA-FM"),
                          ("CW", "CW-U"), ("CW-R", "CW-L"), ("RTTY", "RTTY-L"),
                          ("RTTY-R", "RTTY-U"), ("USB", "USB"), ("AM", "AM")):
            self.assertEqual(rig_mode(saved, FT891_MODES), ft)
        # and back: a station saved on the FT-891 tunes the IC-7300 correctly
        self.assertEqual(rig_mode("DATA-U", IC7300_MODES), "USB-D")
        self.assertEqual(rig_mode("usb-d", IC7300_MODES), "USB-D")
        self.assertEqual(rig_mode("USB-D", []), "USB-D")          # rig's list unknown
        self.assertEqual(rig_mode("WFM", FT891_MODES), "FM")      # nearest it has
        # other radios' names (mode lists from flrig's source)
        k3 = ["LSB", "USB", "CW", "FM", "AM", "DATA", "CW-R", "DATA-R"]
        ft817 = ["LSB", "USB", "CW", "CW-R", "AM", "FM", "DIG", "PKT"]
        ts2000 = ["LSB", "USB", "CW", "FM", "AM", "FSK", "CW-R", "FSK-R"]
        ft1000 = ["LSB", "USB", "CW2.4", "CW500", "AM6.0", "AM2.4", "FM1", "FM2", "RTTY(L)",
                  "RTTY(U)", "PKT(L)", "PKT(FM)"]
        self.assertEqual((rig_mode("USB-D", k3), rig_mode("LSB-D", k3)), ("DATA", "DATA-R"))
        self.assertEqual((rig_mode("USB-D", ft817), rig_mode("FM-D", ft817)), ("DIG", "PKT"))
        self.assertEqual((rig_mode("USB-D", ts2000), rig_mode("RTTY", ts2000)), ("USB", "FSK"))
        self.assertEqual((rig_mode("CW", ft1000), rig_mode("AM", ft1000), rig_mode("FM", ft1000)),
                         ("CW2.4", "AM6.0", "FM1"))
        self.assertEqual(rig_mode("LSB-D", ft1000), "PKT(L)")
        self.assertEqual(rig_mode("FM", ["LSB", "USB", "CW"]), "FM")   # no FM at all: as saved

    def test_tune_ft891(self):
        import fake_flrig
        from flrig_emcomm.rig import Flrig
        srv = fake_flrig.start(port=12395)
        saved = dict(fake_flrig.state)
        try:
            fake_flrig.state.update(xcvr="FT-891", modes=fake_flrig.FT891_MODES, mode="USB")
            rig = Flrig("127.0.0.1", 12395)
            self.assertEqual(rig.tune(7_115_000, "USB-D", 3000), [])
            self.assertEqual(fake_flrig.state["mode"], "DATA-U")
            # another radio on the same address: the list is fetched again
            fake_flrig.state.update(xcvr="IC-7300", modes=fake_flrig.IC7300_MODES)
            rig.set_address("127.0.0.1", 12395)
            rig.tune(7_115_000, "DATA-U", 3000)
            self.assertEqual(fake_flrig.state["mode"], "USB-D")
            self.assertIn("this rig has no DV mode", rig.tune(7_115_000, "DV"))
        finally:
            fake_flrig.state.clear()
            fake_flrig.state.update(saved)
            srv.shutdown()
            srv.server_close()
