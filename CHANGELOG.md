# Changelog

## 1.21 (December 2026)

**New**
- **Lists.** Besides your My List you can keep any number of named lists, for example a big imported list of nets to browse. Pick one in the **List** box (left of Search) or the new **Lists** menu; tabs, Favorites, Search and Sort work the same in every list. **+ New list…** at the bottom of the List box (or **Lists > New list…**) makes one and offers to import stations into it straight away; **Rename this list…**, **Delete this list…** (My List can't be renamed or deleted).
- **Move to My List** (right-click, or the Lists menu): moves the highlighted stations from a named list into My List, onto the tab with the same name (made if missing). Stations already in My List stay where they are.
- Import fills whichever list is showing.
- **Import is two simpler windows.** The one crowded Import window is split in two, each with its own button:
  - **Import / Export…** (blue): an **Import** tab (green **Open file…** for a CSV or Excel file, then check the stations and import) and an **Export** tab (pick the list, the whole list or just the tab you're on, CSV or Excel, then **Export…**; the file is named after the list, e.g. Flrig_EMCOMM_My_List.csv, and Import reads it back exactly as it was). Ctrl+I opens it, and File > Export… opens it on the Export tab.
  - **AI Import…** (purple): 1 tell the AI what you want and **Copy AI prompt**, 2 paste the AI's reply, then **Check list ▶** shows step 3, check the stations and **Import** (**◀ Back** returns to steps 1 and 2).
  - On the check list, click the **☑** header to tick every row (click again to untick them all), and click any other header to sort by it (again to reverse). **Put into tab** ends with **+ New tab…**, and a tab that doesn't exist yet shows **(new tab)** in the Into tab column, so you can see Import will make it.
  - The "Highlighted rows → Send to tab" bar is gone; right-click rows to send them to another tab. Opening a file shows a shorter check list (Frequency, Mode, Band, Name, Into tab, Status); everything in the file is still imported.
- **The AI prompt uses your own location as a grid square** plus the name on the Home chip ("within 50 miles of grid square FM05 (Raleigh, NC)"), so the AI can place you even when the name is a nickname. While portable it uses where you are.
- **Rig > Follow the rig** (on by default): when you tune the radio itself onto a saved station, the list shows and highlights it. Not after Launch (it's already highlighted), never while you're typing in Search, and it never clears your filters.
- **Theme is Light or Dark** (the header switch or the Theme menu). "Follow system setting" is gone; a list that used it keeps the theme it was showing.
- **No more desktop-shortcut questions or menu items**: the installers make the desktop and menu icons (Setup.exe on Windows, linux_install.sh on Linux).
- **Set Rig is now Launch** (the green button; right-click **Launch this station**). It tunes the rig to the station, the same as a double-click or Enter.
- **Light | Dark switch** in the header, outlined so it shows on the black header; the theme in use is filled in. Switching theme now keeps the window's size and place (it used to change size on Windows).
- The static "Double-click = set rig" and "Shared on 2+ tabs" labels at the right of the toolbar are gone. A shared (lavender) station's tabs now show right after its name in the details bar: **On tabs: Emergency (home), Nets-V…**
- **Home location and going portable.** A chip at the end of the search row shows where distances are measured from (**Home: FM05 · Raleigh, NC**); click it to change. The location window takes a grid square or latitude, longitude, keeps **Recent places** (one click each), and while you're away **Back to home** is one click. Using a place "just while portable" keeps your saved home; the chip turns orange and says **Portable**. **Rig > Home location** opens the same window.
- **"Where are you?" reminder**: a yellow strip for anyone who hasn't set a location yet (**Set my location** / **Not now**). Lists saved before 1.21 count as set, so existing users don't see it.
- The built-in location (used only until you set yours) is now **Lebanon, Kansas** (EM09), the middle of the lower 48, instead of Raleigh.
- **Frequency display:** two choices now (Station > Frequency display, or click the big readout). **kHz** shows 7153 with no comma and only the decimals it needs (10100.8), so it pastes straight into logging software, rig-control boxes and spreadsheets. **MHz** shows 7.153.000, like the rig (it was the "Rig style" choice; that setting carries over). Typing 7.153.000 in Add/Edit is read as MHz.
- **Shares flrig better with other programs** (RigPanel, WSJT-X, fldigi): it waits up to 5 seconds for flrig (was 2), and shows "not connected" only after three missed readings in a row, so a busy flrig no longer makes it flicker. If flrig isn't running at all, "not connected" still shows at once.
- Needs Python 3.9 or newer to run from the source code (tested on 3.9, 3.10 and 3.12; 3.8 has reached end of life). The ready-built Windows and Linux programs need no Python.
- **Mode names follow the radio.** A station saved as USB-D (the IC-7300 name) now tunes the FT-891 to DATA-U instead of staying in USB, and the other way round. The app uses the mode list flrig reports for the connected rig and knows the names flrig uses across its radios: DATA-U / DATA-L (Yaesu), DATA / DATA-R (Elecraft), DIG and PKT (FT-817 / 857 / 897), FSK (Kenwood), CW-U / CW-L, CWR, NFM, PKTUSB, DIGU and more. A radio with no data mode gets plain USB / LSB; a mode the radio lacks entirely (FM on an IC-718) is reported in the status bar. Checked against all 104 mode lists in flrig's source. (Found on the FT-891, 2026-12-04.)
- **An empty table says why.** When the filters hide every station, a note in the table explains it, for example "Reach only finds stations that have a Reach set, and none of the 312 stations on ARRL Net List do", or that "Within 100 mi" needs station locations, or which band and search matched nothing, with a **✕ Clear Search** button. An empty tab or Favorites says how to add stations.
- **✕ Clear Search** button in the search row (after Sort): grey while nothing is filtered, orange with a count (**✕ Clear Search (3)**) while Search, Reach or a band pill is narrowing the list. One click empties Search, sets Reach to Any reach and the band to All; the list, the tab and the sort order stay as they are.
- Search row tidied: the **Band** box is gone (the band pills do the same in one click), the "e.g." hint is gone, and the **✕** that clears Search now sits inside the search box, shown only while there's text.
- The **All** band pill is green: solid green (the Set Rig green) while no band is picked, a green outline and text once you pick a band, so the way back is easy to find.
- **One-click band buttons** under the tabs: round pills with bold text, grouped **Ham** (All, 160m, 80m, 40m…) and **Broadcast** (MW, 49m, 41m…), so they look different from the square tab buttons. One click shows just one band on the tab you're on, e.g. Nets-V + 40m = the 40 m voice nets. Only the bands in the list being shown appear; the picked one is tinted blue. The same filter as the Band box, which follows along.
- Easier to read: every drop-down (main window, Import and Edit) and its pop-up list use bold text, and hint text is darker (lighter in the dark theme).
- **+ New tab** button (gold, like ATU Tune) at the end of the row of tab buttons: adds a tab to the list being shown (the same as Tabs > New tab…).
- **Import reads Excel files.** **Open file…** takes `.xlsx` spreadsheets (the first sheet), opens in your **Downloads** folder the first time and then in the last folder you used. Before, it opened in the program's own folder, which looked empty.
- Import understands more column names (Net Name, Day(s) & Time, Digital Mode(s), Operating Notes…). A **Category** column goes into the comments instead of becoming a tab name. Net kinds in the Mode column become radio modes: Voice → LSB below 10 MHz / USB above, Data / Digital / JS8 / Olivia… → USB-D; real rig modes (RTTY, CW…) are kept.
- **Schedule sorts in time order**, not A to Z: every-day nets first, then Monday to Sunday, each by time (as shown, in the zone you picked); schedules with no time last. Time ranges convert correctly ("Thu 9:00–9:30 PM" no longer turns the first time into 9:00 AM), plural day names ("Tuesdays") move across midnight too, and "19:30 Local" shows as "19:30 EST".
- **Schedule times in your own time zone.** **Station > Schedule times**: *My time zone* (the default, taken from the computer's clock), *Eastern (as stored)* or *UTC*. Schedules are still typed in Eastern (or with a zone after the time: `21:00 UTC`, `6 PM PT`, `2200Z`) and only converted for display, so nothing in your list changes. Days move when a time crosses midnight (Thu 10 PM EST = Fri 03:00 UTC); "10:00 PM EDT / 9:00 PM EST" pairs show the one in use today; "9 ish" counts as 9:00. The column heading names the zone shown, and the details bar also shows the schedule as listed. Standard library only (US daylight-time rules built in).
- **`FlrigEMCOMM.bat`** (for testing on Windows): double-click to run the app straight from the code, no build. It uses its own copy of your station list in `%APPDATA%\Flrig EMCOMM Test`, which carries over from build to build, so your installed copy's list is never changed (the `FLRIG_EMCOMM_DATA` setting points the app there).
- Saved data version 10: adds the named lists. Your My List loads untouched.
- **More station lists to import** (optional, attached to the release and in `extras/`): 510 amateur radio nets, 66 HF digital nets, 257 AM stations of 50 kW in the US and Canada, 18 more weather and signal stations, and 16 stations to decode with fldigi. Import one into My List, or keep it apart with **Lists > New list…**.

## 1.19 (November 2026)

**New**
- Linux release as `FlrigEMCOMM_Ver_1.19_Linux.tar.gz`: ready-built, nothing to compile. Paste three lines (docs/Installing_Flrig_EMCOMM_on_Linux.pdf) and it unpacks into `~/Applications/Flrig EMCOMM Ver 1.19`, adds the menu entry and desktop icon, offers to remove older versions (never newer ones) and starts the app. Updates are the same three lines.
- Linux: the station list, settings and log now live in `~/.local/share/flrig-emcomm`, outside the program folder, so installing, updating or removing never touches them. The first start copies your list from the AppImage folder or the 1.18 install; the old copy is left as a backup.
- Windows: installs in **Program Files (x86)\Flrig EMCOMM** for all users (asks for administrator permission), like RigPanel and DigiApp Launcher. The station list, settings and log now live in `%APPDATA%\Flrig EMCOMM`. The installer removes the old per-user 1.18 install, and the first start copies your list over; the old copy is left as a backup.
- Windows installer: comes to the front after the permission prompt, instead of staying hidden behind other windows as a taskbar button.
- Code tidy-up (no change in how the app works): the Import reader and review step are split into small, separately tested functions (`importer.parse_station_table`, `classify_rows`, `import_message`); unused leftovers removed. 18 self-tests.
- `bash build_linux.sh` makes the .tar.gz (`--appimage` also makes the AppImage), in `output/`.

## 1.18 (October 2026), first public release

**New**
- Windows installer (`FlrigEMCOMM_Setup_1.18.exe`, no admin needed), plus a plain Windows `.exe` and a Linux AppImage: nothing else to install. The app puts its own icon on the desktop (and in the Linux app menu) and keeps its list next to itself.
- App icon (HF rig with radio waves).
- First start asks for your location (grid square or lat, lon) so distances are right.
- ✔ Reliable mark for go-to stations (**R** key, column, "Reliable first" sort).
- Clone a station with a new frequency (Ctrl+D, right-click, or *Save + clone* in Edit); *Save + another freq* in Add.
- Frequency display: kHz, MHz or rig style (7.115.000). Click the big readout to switch.
- Nets split into **Nets-V** (voice) and **Nets-D** (digital).
- Hotkeys box (bottom right) and Help > Keyboard shortcuts (F1); many new shortcuts (Ctrl+Tab, Ctrl+1…9, Ctrl+A, Ctrl+I, Ctrl+L).
- Hovering over a cut-off comment shows all of it.
- Add station starts from the rig's current frequency, mode and filter.
- Window size and position are remembered.
- Linux: proper fonts, follows the system dark mode, dialogs open on the right monitor.
- Linux one-command install: `bash linux_install.sh` builds, installs (menu + desktop icon) and starts the app; `update_linux.sh` updates from the newest zip in Downloads. Your list is kept.
- Problems are written to `flrig_emcomm.log` for bug reports.

**Fixed**
- Import: a closing line from an AI ("Enjoy!") no longer shows up as a broken row.

**Inside**
- Code split from one 4,500-line file into focused modules; icons and the starter station list are now separate files; tests added.

## 1.1 (October 2026)
- Favorites, sorting, search, Emergency Guide stations; tabs, shared stations, import tool with AI prompts, dashboard look, light/dark themes, ATU Tune.

## 1.0
- First version: tabbed station list tuning the IC-7300 through flrig.
