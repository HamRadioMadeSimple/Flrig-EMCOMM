<p align="center"><img src="images/icon_1024.png" width="96" alt=""></p>

<h1 align="center">Flrig EMCOMM</h1>

<p align="center">An organized station list that tunes your radio.<br>
Double-click a station and <a href="http://www.w1hkj.org/">flrig</a> sets the frequency, mode and filter.</p>

<p align="center"><b><a href="../../releases/latest">⬇ Download for Windows or Linux</a></b></p>

<p align="center"><b>Download:</b> <a href="https://github.com/HamRadioMadeSimple/Flrig-EMCOMM/releases/latest">Releases page</a> · <b>Guides:</b> <a href="docs">docs</a> · <b>Video:</b> <a href="https://youtu.be/0d19R0u-9FM">Flrig EMCOMM on YouTube</a> · <b>Website:</b> <a href="https://hamradiomadesimple.github.io/">hamradiomadesimple.github.io</a></p>

![Flrig EMCOMM, dark theme](images/screenshot_dark.png)

## What it does

- **One click to the station.** Double-click (or press Enter) and the rig goes there: frequency, mode and filter. A single click only highlights.
- **Tabs for everything you listen to:** Favorites, Nets (voice and digital), Emergency, Weather & Time, Shortwave, AM and FM broadcast, Ham Digital, CW, 10m FM. Add your own tabs and drag them into order.
- **Starter list included:** WWV, VOLMET, USCG weather, Hurricane Watch Net, MAGNET, AmRRON, GhostNet, FT8/FT4/JS8/WSPR and more.
- **★ Favorites and ✔ Reliable marks** so the stations that usually come in are always at the top.
- **Find things fast:** search anything (name, 7.268 or 7268, mode, band, town, schedule), filter by band or by distance from home, sort by any column or by most used.
- **Build lists with any AI.** **AI Import** writes a ready-made request for ChatGPT, Claude, Copilot and others, then reads the reply, flags duplicates and lets you review before anything is added. CSV and Excel files work too (**Import / Export**), and Export saves a list or one tab to share or back up.
- **Live rig readout** with UTC clock, **ATU Tune** button, and kHz / MHz / rig-style frequency display.
- **Light and dark themes**, adjustable text size, works on two monitors, full keyboard shortcuts (press **F1**).

![Light theme with the Hotkeys box open](images/screenshot_light.png)

## Install

You need **flrig** set up and talking to your radio. Its XML-RPC server (port 12345) is on by default.

| | Download | Steps |
| --- | --- | --- |
| **Windows 10/11** | `FlrigEMCOMM_Setup_1.21.exe` | Double-click and follow the steps (click **Yes** at the administrator prompt; it installs in Program Files). If Windows says *"Windows protected your PC"*, click **More info > Run anyway**. |
| **Linux** (Mint 21+, Ubuntu 22.04+, most others) | `FlrigEMCOMM_Ver_1.21_Linux.tar.gz` | Save it in Downloads, open a terminal and paste the three lines from [Installing on Linux](docs/Installing_Flrig_EMCOMM_on_Linux.pdf). It unpacks into *~/Applications/Flrig EMCOMM Ver 1.21*, adds the menu entry and desktop icon, and starts the app. Updates: the same three lines with the new file. Or use `FlrigEMCOMM-x86_64.AppImage`: make it executable and double-click. From the source code: `bash linux_install.sh`. |

Nothing else to install. On first start the app asks where you are (grid square is fine) and puts an icon on your desktop. Your stations are saved in `flrig_stations.json`, in `%APPDATA%\Flrig EMCOMM` on Windows and `~/.local/share/flrig-emcomm` on Linux, never in the program folder. Copy that file to back up or move your list.

### Want more stations? KW3KW's full list

The app starts with a general list that works anywhere. KW3KW's own list has 300 stations: nearly all of the starter list plus more emergency, military and aviation HF, shortwave broadcasters, VarAC calling frequencies, US clear-channel AM stations, and AM/FM stations around Raleigh, NC. Download [`KW3KW_Station_List.csv`](extras/KW3KW_Station_List.csv) (also attached to each release), then in Flrig EMCOMM click **Import / Export…**, then **Open file…**, choose the file and review. Duplicates are flagged, so nothing is added twice.

More ready-made lists, each also in [`extras/`](extras) and attached to each release. Import one into My List, or keep a big one apart with **Lists > New list…**:

| File | What's in it |
| --- | --- |
| [`Amateur_Radio_Nets.csv`](extras/Amateur_Radio_Nets.csv) | 510 amateur nets: voice, digital and CW (W1AW bulletins and code practice), with schedules |
| [`HF_Digital_Nets.csv`](extras/HF_Digital_Nets.csv) | 66 HF digital nets (MAGNET, NBEMS, JS8, VarAC…), with modes and schedules |
| [`AM_50kW_US_Canada.csv`](extras/AM_50kW_US_Canada.csv) | 257 AM broadcast stations of 50 kW in the US and Canada, with locations for the Miles column |
| [`Weather_and_Time.csv`](extras/Weather_and_Time.csv) | 18 more weather and signal stations: VOLMET night frequencies, US Coast Guard weather fax, NAVTEX, NCDXF beacons, CB channels 9 and 19 |
| [`Fldigi_Decode_Stations.csv`](extras/Fldigi_Decode_Stations.csv) | 16 stations to decode with fldigi: Shortwave Radiogram, German weather service RTTY and fax, NMF Boston SITOR-B |

Printable guides (PDF): [Windows install](docs/Installing_Flrig_EMCOMM_on_Windows.pdf) · [Linux install](docs/Installing_Flrig_EMCOMM_on_Linux.pdf) · [User guide](docs/Flrig_EMCOMM_User_Guide.pdf)

### Run from the source code

Needs Python 3.9 or newer with Tk (Windows: the python.org installer; Linux: `sudo apt install python3-tk`).

```
git clone https://github.com/HamRadioMadeSimple/Flrig-EMCOMM.git
cd Flrig-EMCOMM
python3 run.py
```

## Tested with

Icom IC-7300 through flrig 2.0 on Windows 11 and Linux Mint 22. Any radio flrig supports should work; reports from other rigs are welcome.

## Help and feedback

Open an [issue](../../issues) with a screenshot and, if something went wrong, the file `flrig_emcomm.log` from the same folder as your station list (`%APPDATA%\Flrig EMCOMM` on Windows, `~/.local/share/flrig-emcomm` on Linux).

Want to help with the code? See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright © 2026 KW3KW. Free software under the [GNU General Public License v3.0 or later](LICENSE), the same license as flrig and fldigi.

Flrig EMCOMM is an independent project and is not part of flrig. Credits for the parts that are not ours: [NOTICE.md](NOTICE.md).
