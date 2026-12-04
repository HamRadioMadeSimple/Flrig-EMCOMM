"""Talking to flrig over XML-RPC."""

import logging
import threading
import xmlrpc.client

log = logging.getLogger(__name__)


# ==========================================================================
# Mode names differ between radios: the IC-7300's USB-D is the FT-891's DATA-U, and so on.
# Each group is one mode under the names flrig uses for different rigs; a station keeps the
# name it was saved with and is tuned with the name the connected rig uses.
# ==========================================================================
MODE_GROUPS = [
    # data on the upper / lower sideband (Elecraft calls them DATA / DATA-R; the FT-817 family
    # has one DIG mode whose sideband is set in the radio's menu)
    ("USB-D", "DATA-U", "DATA-USB", "PKTUSB", "PKT-U", "USB-DATA", "D-USB", "DIG-U", "DIGU",
     "USB-D1", "DATA", "USER-U", "PSK-U", "DIG", "DIGI"),
    ("LSB-D", "DATA-L", "DATA-LSB", "PKTLSB", "PKT-L", "PKT(L)", "LSB-DATA", "D-LSB", "DIG-L", "DIGL",
     "LSB-D1", "DATA-R", "USER-L", "PSK-L", "DIG", "DIGI"),
    ("FM-D", "DATA-FM", "PKTFM", "PKT-FM", "PKT(FM)", "D-FM", "FM-D1", "PKT", "DATA-FMN"),
    ("AM-D", "DATA-AM", "D-AM", "AM-D1"),
    ("CW", "CW-U", "CW-USB", "CWU", "UCW", "CW2.4", "CW500", "A1A"),
    ("CW-R", "CW-L", "CW-LSB", "CWL", "LCW", "CWR"),
    ("RTTY", "RTTY-L", "RTTY(L)", "RTTY-LSB", "FSK", "F1B"),
    ("RTTY-R", "RTTY-U", "RTTY(U)", "RTTY-USB", "FSK-R"),
    ("FM", "NFM", "FM-N", "FMN", "FM-M", "FM1", "FM(1)"),
    ("AM", "AMW", "AM6.0", "H3E", "AM-N", "AMN", "AM-2", "AM2.4"),
    ("WFM", "W-FM", "FM-W", "FMW"),
]
# A rig with no such mode at all gets the nearest one it has: data without a data mode is
# plain USB / LSB (how those radios run digital), RTTY is received on LSB / USB.
MODE_FALLBACK = {"USB-D": "USB", "LSB-D": "LSB", "FM-D": "FM", "AM-D": "AM",
                 "RTTY": "LSB", "RTTY-R": "USB", "CW-R": "CW", "WFM": "FM"}


def _match(mode, have):
    if mode.upper() in have:
        return have[mode.upper()]
    for group in MODE_GROUPS:
        if mode.upper() in group:
            for name in group:
                if name in have:
                    return have[name]
    return None


def rig_mode(mode, rig_modes):
    """The connected rig's own name for a station's mode. rig_modes: flrig's rig.get_modes
    list (empty = unknown, send the name as saved)."""
    if not mode or not rig_modes:
        return mode
    have = {m.upper(): m for m in rig_modes}
    found = _match(mode, have)
    if found is None:
        # the group's own name first (a DATA-U station on a rig without data: USB)
        base = next((g[0] for g in MODE_GROUPS if mode.upper() in g), mode.upper())
        fb = MODE_FALLBACK.get(base)
        found = _match(fb, have) if fb else None
    return found or mode


# ==========================================================================
# flrig XML-RPC client
# ==========================================================================
# How long to wait for one flrig reply. flrig answers one program at a time, so while
# another flrig client (RigPanel, WSJT-X, fldigi...) is mid-job a reply can take a few seconds.
RPC_TIMEOUT_S = 5.0


class TimeoutTransport(xmlrpc.client.Transport):
    def __init__(self, timeout=RPC_TIMEOUT_S):
        super().__init__()
        self.timeout = timeout

    def make_connection(self, host):
        conn = super().make_connection(host)
        conn.timeout = self.timeout
        return conn


class Flrig:
    def __init__(self, host, port):
        self.lock = threading.Lock()
        self.xcvr = None
        self.modes = []          # the rig's mode names, from flrig
        self.set_address(host, port)

    def set_address(self, host, port):
        with self.lock:
            self.url = f"http://{host}:{port}/RPC2"
            self.proxy = xmlrpc.client.ServerProxy(
                self.url, transport=TimeoutTransport(RPC_TIMEOUT_S), allow_none=True)
            self.xcvr = None
            self.modes = []

    def call(self, method, *args):
        with self.lock:
            return getattr(self.proxy, method)(*args)

    def tune(self, freq_hz, mode=None, bw=None):
        """Mode first (it can reset the filter), then bandwidth, then frequency."""
        warnings = []
        if mode:
            if not self.modes:
                try:
                    self.modes = [str(m) for m in self.call("rig.get_modes")]
                except Exception:
                    log.debug("Optional step skipped", exc_info=True)
            send = rig_mode(mode, self.modes)
            if self.modes and send not in self.modes:
                warnings.append(f"this rig has no {mode} mode")
            try:
                self.call("rig.set_mode", send)
            except Exception as ex:
                warnings.append(f"mode {send} not accepted ({ex})")
        if bw:
            try:
                self.call("rig.set_bandwidth", int(bw))
            except Exception as ex:
                warnings.append(f"bandwidth {bw} not accepted ({ex})")
        self.call("rig.set_vfo", float(freq_hz))
        return warnings

    def atu_tune(self):
        """Start the rig's antenna tuner, same as flrig's Tune button."""
        try:
            self.call("rig.tune")
            return
        except xmlrpc.client.Fault as ex:
            fault = ex
        # Explain clearly if this flrig build doesn't offer the command
        try:
            methods = [m for m in self.call("system.listMethods") if "tune" in m.lower()]
        except Exception:
            methods = []
        hint = f" flrig offers: {', '.join(methods)}" if methods else ""
        raise RuntimeError(f"flrig refused the tune command ({fault.faultString}).{hint}")

    def status(self):
        st = {"freq": int(float(self.call("rig.get_vfo")))}
        try:
            st["mode"] = str(self.call("rig.get_mode"))
        except Exception:
            st["mode"] = ""
        try:
            bw = self.call("rig.get_bw")
            st["bw"] = str(bw[0]) if isinstance(bw, (list, tuple)) and bw else str(bw)
        except Exception:
            st["bw"] = ""
        if self.xcvr is None:
            try:
                self.xcvr = str(self.call("rig.get_xcvr"))
            except Exception:
                self.xcvr = ""
            try:
                st["modes"] = self.modes = [str(m) for m in self.call("rig.get_modes")]
            except Exception:
                log.debug("Optional step skipped", exc_info=True)
        st["xcvr"] = self.xcvr
        return st
