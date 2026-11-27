#!/usr/bin/env python3
# MacPilot – Systemzentrale für das MacBook Pro (2015) unter Linux
#
# Native GTK4/libadwaita-App, nur Pakete aus den offiziellen Repos:
#   sudo pacman -S --needed python python-gobject python-cairo gtk4 libadwaita
#
# Aufruf:  macpilot              App starten
#          macpilot --diagnose   erkannte Sensoren und Geräte im Terminal ausgeben

import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections import deque

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk  # noqa: E402

import cairo  # noqa: E402

APP_ID = "de.frankie.MacPilot"
APP_NAME = "MacPilot"
VERSION = "1.0.0"

SYS = os.environ.get("MACPILOT_SYSFS", "/sys")
TICK_SECONDS = 2
HISTORY_LEN = 90  # 90 × 2 s = 3 Minuten Verlauf
APPLE_CYCLE_LIMIT = 1000  # Apple-Richtwert für MacBooks ab 2010
HERE = os.path.dirname(os.path.realpath(__file__))
CONFIG_PATH = os.path.join(GLib.get_user_config_dir(), "macpilot", "config.json")

MODEL_NAMES = {
    "MacBookPro11,4": "MacBook Pro (Retina, 15\", Mid 2015)",
    "MacBookPro11,5": "MacBook Pro (Retina, 15\", Mid 2015, dGPU)",
    "MacBookPro12,1": "MacBook Pro (Retina, 13\", Early 2015)",
    "MacBookPro11,1": "MacBook Pro (Retina, 13\", 2013/2014)",
    "MacBookPro11,2": "MacBook Pro (Retina, 15\", 2013/2014)",
    "MacBookPro11,3": "MacBook Pro (Retina, 15\", 2013/2014, dGPU)",
    "MacBookAir7,2": "MacBook Air (13\", 2015/2017)",
}

# Bekannte SMC-Schlüssel (applesmc). Bedeutungen sind Näherungen aus der Community.
SMC_LABELS = {
    "TA0P": "Umgebungsluft", "Ta0P": "Umgebungsluft", "TA0V": "Umgebungsluft",
    "TB0T": "Akku", "TB1T": "Akku, Sensor 1", "TB2T": "Akku, Sensor 2", "TB3T": "Akku, Sensor 3",
    "TC0P": "CPU-Umgebung", "TC0E": "CPU (virtuell)", "TC0F": "CPU (gefiltert)",
    "TC0D": "CPU-Die", "TC0H": "CPU-Kühlkörper",
    "TC1C": "CPU-Kern 1", "TC2C": "CPU-Kern 2", "TC3C": "CPU-Kern 3", "TC4C": "CPU-Kern 4",
    "TCGC": "Intel-Grafik (PECI)", "TCSA": "System Agent (PECI)", "TCXC": "CPU (PECI)",
    "TG0P": "GPU-Umgebung", "TG0D": "GPU-Die", "TG0H": "GPU-Kühlkörper", "TG1D": "GPU-Die 2",
    "TH0A": "SSD, Sensor A", "TH0B": "SSD, Sensor B", "TH0C": "SSD, Sensor C",
    "TH0F": "SSD", "TH0P": "SSD-Umgebung", "TH0V": "SSD",
    "TM0P": "Arbeitsspeicher-Umgebung", "TM0S": "Arbeitsspeicher",
    "TPCD": "Plattform-Controller (PCH)", "TP0P": "PCH-Umgebung",
    "Ts0P": "Handballenauflage", "Ts1P": "Handballenauflage 2",
    "Ts0S": "Gehäuseunterseite", "Ts1S": "Gehäuseunterseite 2",
    "TW0P": "WLAN-Modul", "Tm0P": "Hauptplatine", "TI0P": "Thunderbolt", "TI1P": "Thunderbolt 2",
    "Th1H": "Heatpipe 1", "Th2H": "Heatpipe 2", "TL0P": "Display", "TL1P": "Display 2",
}

STATUS_DE = {
    "Charging": "Wird geladen",
    "Discharging": "Entlädt",
    "Full": "Voll geladen",
    "Not charging": "Lädt nicht (am Netzteil)",
    "Unknown": "Unbekannt",
}

PROFILE_DE = {"power-saver": "Sparen", "balanced": "Ausgewogen", "performance": "Leistung"}


# --------------------------------------------------------------------------- Helfer

def read(path, default=None):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read().strip()
    except OSError:
        return default


def read_int(path, default=None):
    try:
        return int(read(path))
    except (TypeError, ValueError):
        return default


def num(x, digits=1):
    """Zahl im deutschen Format."""
    return f"{x:,.{digits}f}".replace(",", " ").replace(".", ",").replace(" ", ".")


def human_bytes(n):
    for unit, size in (("TB", 1 << 40), ("GB", 1 << 30), ("MB", 1 << 20), ("KB", 1 << 10)):
        if n >= size:
            return f"{num(n / size, 1)} {unit}"
    return f"{n} B"


def human_duration(seconds):
    seconds = int(seconds)
    d, rest = divmod(seconds, 86400)
    h, rest = divmod(rest, 3600)
    m = rest // 60
    if d:
        return f"{d} {'Tag' if d == 1 else 'Tage'}, {h} Std."
    if h:
        return f"{h} Std. {m:02d} Min."
    return f"{m} Min."


def dir_size(path):
    total = 0
    for root, _dirs, files in os.walk(path, onerror=lambda e: None):
        for name in files:
            try:
                total += os.lstat(os.path.join(root, name)).st_size
            except OSError:
                pass
    return total


def run_in_thread(func, callback):
    """func() im Hintergrund, callback(result) im GTK-Hauptthread."""
    def worker():
        try:
            result = func()
        except Exception as exc:  # noqa: BLE001
            result = exc
        GLib.idle_add(callback, result)
    threading.Thread(target=worker, daemon=True).start()


def load_config():
    defaults = {"heat_warning": True, "heat_threshold": 90}
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            defaults.update(json.load(f))
    except (OSError, ValueError):
        pass
    return defaults


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except OSError:
        pass


# --------------------------------------------------------------------------- Sensoren

class Battery:
    def __init__(self):
        self.path = None
        self.ac_paths = []
        base = os.path.join(SYS, "class/power_supply")
        try:
            entries = sorted(os.listdir(base))
        except OSError:
            entries = []
        for name in entries:
            p = os.path.join(base, name)
            kind = read(os.path.join(p, "type"))
            if kind == "Battery" and read(os.path.join(p, "scope")) != "Device" and not self.path:
                self.path = p
            elif kind == "Mains":
                self.ac_paths.append(p)

    def _val(self, name):
        return read_int(os.path.join(self.path, name))

    def snapshot(self):
        s = {"present": bool(self.path)}
        s["ac_online"] = any(read_int(os.path.join(p, "online"), 0) == 1 for p in self.ac_paths)
        if not self.path:
            return s
        s["status_raw"] = read(os.path.join(self.path, "status"), "Unknown")
        s["status"] = STATUS_DE.get(s["status_raw"], s["status_raw"])
        s["capacity"] = self._val("capacity")
        s["cycles"] = self._val("cycle_count")
        s["manufacturer"] = read(os.path.join(self.path, "manufacturer"), "")
        s["model"] = read(os.path.join(self.path, "model_name"), "")
        s["technology"] = read(os.path.join(self.path, "technology"), "")
        volt = self._val("voltage_now")
        vmin = self._val("voltage_min_design") or volt
        s["voltage"] = volt / 1e6 if volt else None

        if self._val("energy_full") is not None:  # µWh
            now, full, design = (self._val(k) for k in ("energy_now", "energy_full", "energy_full_design"))
            to_wh = lambda v: v / 1e6 if v is not None else None  # noqa: E731
        else:  # µAh
            now, full, design = (self._val(k) for k in ("charge_now", "charge_full", "charge_full_design"))
            to_wh = lambda v: v * vmin / 1e12 if (v is not None and vmin) else None  # noqa: E731
        s["now_wh"], s["full_wh"], s["design_wh"] = to_wh(now), to_wh(full), to_wh(design)
        s["health"] = (full / design * 100) if (full and design) else None
        if s["capacity"] is None and now and full:
            s["capacity"] = round(now / full * 100)

        power = self._val("power_now")
        if power is not None:
            s["power_w"] = abs(power) / 1e6
        else:
            cur = self._val("current_now")
            s["power_w"] = abs(cur) * volt / 1e12 if (cur is not None and volt) else None

        s["time_left"] = None
        pw = s["power_w"]
        if pw and pw > 0.3 and s["now_wh"] is not None:
            if s["status_raw"] == "Discharging":
                s["time_left"] = s["now_wh"] / pw * 3600
            elif s["status_raw"] == "Charging" and s["full_wh"]:
                s["time_left"] = max(0.0, s["full_wh"] - s["now_wh"]) / pw * 3600
        return s


class Hwmon:
    @staticmethod
    def scan():
        temps, fans = [], []
        base = os.path.join(SYS, "class/hwmon")
        try:
            entries = sorted(os.listdir(base), key=lambda n: int(re.sub(r"\D", "", n) or 0))
        except OSError:
            entries = []
        for h in entries:
            root = os.path.join(base, h)
            chip = read(os.path.join(root, "name"), h)
            dirs = [root] + ([os.path.join(root, "device")] if os.path.isdir(os.path.join(root, "device")) else [])
            seen = set()
            for d in dirs:
                try:
                    files = os.listdir(d)
                except OSError:
                    continue
                for f in sorted(files):
                    m = re.fullmatch(r"(temp|fan)(\d+)_input", f)
                    if not m or f in seen:
                        continue
                    seen.add(f)
                    kind, idx = m.groups()
                    raw = read_int(os.path.join(d, f))
                    if raw is None:
                        continue
                    label = read(os.path.join(d, f"{kind}{idx}_label"), "") or ""
                    key = f"{h}/{kind}{idx}"
                    if kind == "temp":
                        c = raw / 1000
                        if c <= 1 or c > 127:  # nicht bestückte SMC-Sensoren
                            continue
                        temps.append({"key": key, "chip": chip, "label": label.strip(), "c": c})
                    else:
                        fans.append({
                            "key": key, "chip": chip, "label": label.strip(), "rpm": raw,
                            "min": read_int(os.path.join(d, f"fan{idx}_min")),
                            "max": read_int(os.path.join(d, f"fan{idx}_max")),
                        })
        return temps, fans

    @staticmethod
    def pretty_temp(t):
        chip, label = t["chip"], t["label"]
        if chip == "applesmc":
            return SMC_LABELS.get(label, "SMC-Sensor"), label
        if chip == "coretemp":
            if label.startswith("Package"):
                return "CPU-Paket", "coretemp"
            m = re.match(r"Core (\d+)", label)
            return (f"CPU-Kern {int(m.group(1)) + 1}" if m else label or "CPU"), "coretemp"
        names = {"nvme": "NVMe-SSD", "acpitz": "ACPI-Zone", "amdgpu": "AMD-Grafik", "radeon": "AMD-Grafik",
                 "pch_wildcat_point": "Plattform-Controller", "iwlwifi_1": "WLAN", "BAT0": "Akku"}
        return (f"{names.get(chip, chip)}{' · ' + label if label else ''}"), chip

    @staticmethod
    def pretty_fan(f, index, count):
        label = f["label"].lower()
        if "left" in label:
            return "Lüfter links"
        if "right" in label:
            return "Lüfter rechts"
        return "Lüfter" if count == 1 else f"Lüfter {index + 1}"

    @staticmethod
    def cpu_temp(temps):
        core = [t for t in temps if t["chip"] == "coretemp"]
        for t in core:
            if t["label"].startswith("Package"):
                return t["c"]
        if core:
            return max(t["c"] for t in core)
        for key in ("TC0P", "TC0E", "TC0F", "TCXC"):
            for t in temps:
                if t["chip"] == "applesmc" and t["label"] == key:
                    return t["c"]
        return max((t["c"] for t in temps), default=None)


class CpuSampler:
    def __init__(self):
        self.prev = None
        self.ncpu = os.cpu_count() or 1

    def sample(self):
        lines = (read("/proc/stat", "") or "").splitlines()
        rows = []
        for ln in lines:
            if ln.startswith("cpu"):
                parts = ln.split()
                vals = list(map(int, parts[1:]))
                idle = vals[3] + (vals[4] if len(vals) > 4 else 0)
                rows.append((sum(vals), idle))
        usage = []
        if self.prev and len(self.prev) == len(rows):
            for (t, i), (pt, pi) in zip(rows, self.prev):
                dt = t - pt
                usage.append(0.0 if dt <= 0 else max(0.0, min(100.0, (1 - (i - pi) / dt) * 100)))
        self.prev = rows
        total = usage[0] if usage else 0.0
        freqs = []
        cpu_base = os.path.join(SYS, "devices/system/cpu")
        for n in range(self.ncpu):
            f = read_int(os.path.join(cpu_base, f"cpu{n}/cpufreq/scaling_cur_freq"))
            if f:
                freqs.append(f)
        ghz = (sum(freqs) / len(freqs) / 1e6) if freqs else None
        return {"total": total, "cores": usage[1:], "ghz": ghz}


def memory_info():
    info = {}
    for ln in (read("/proc/meminfo", "") or "").splitlines():
        k, _, v = ln.partition(":")
        try:
            info[k] = int(v.split()[0]) * 1024
        except (IndexError, ValueError):
            pass
    total = info.get("MemTotal", 0)
    avail = info.get("MemAvailable", 0)
    used = total - avail
    swap_total = info.get("SwapTotal", 0)
    swap_used = swap_total - info.get("SwapFree", 0)
    return {"total": total, "used": used, "pct": used / total * 100 if total else 0,
            "swap_total": swap_total, "swap_used": swap_used}


class ProcSampler:
    def __init__(self):
        self.prev = {}
        self.prev_time = None
        self.hz = os.sysconf("SC_CLK_TCK")
        self.page = os.sysconf("SC_PAGE_SIZE")
        self.ncpu = os.cpu_count() or 1
        self.uid = os.getuid()

    def sample(self):
        now = time.monotonic()
        cur, procs = {}, []
        elapsed = (now - self.prev_time) if self.prev_time else None
        for entry in os.scandir("/proc"):
            if not entry.name.isdigit():
                continue
            pid = int(entry.name)
            stat = read(f"/proc/{pid}/stat")
            if not stat:
                continue
            try:
                lp, rp = stat.index("("), stat.rindex(")")
                name = stat[lp + 1:rp]
                rest = stat[rp + 2:].split()
                ticks = int(rest[11]) + int(rest[12])
                rss = int(rest[21]) * self.page
                uid = entry.stat().st_uid
            except (ValueError, IndexError, OSError):
                continue
            cur[pid] = ticks
            if rss == 0:  # Kernel-Threads ausblenden
                continue
            cpu = 0.0
            if elapsed and pid in self.prev:
                cpu = (ticks - self.prev[pid]) / self.hz / elapsed / self.ncpu * 100
            procs.append({"pid": pid, "name": name, "cpu": max(0.0, cpu), "rss": rss, "own": uid == self.uid})
        self.prev, self.prev_time = cur, now
        return procs


class Backlight:
    """Bildschirm (subsystem 'backlight') oder Tastatur (subsystem 'leds')."""

    def __init__(self, subsystem, path):
        self.subsystem = subsystem
        self.path = path
        self.name = os.path.basename(path)
        self.max = read_int(os.path.join(path, "max_brightness"), 0) or 0
        self._bus = None

    @classmethod
    def find_display(cls):
        base = os.path.join(SYS, "class/backlight")
        try:
            names = os.listdir(base)
        except OSError:
            return None
        prio = {"firmware": 0, "platform": 1, "raw": 2}
        cands = []
        for n in names:
            p = os.path.join(base, n)
            cands.append((prio.get(read(os.path.join(p, "type"), "raw"), 3),
                          -(read_int(os.path.join(p, "max_brightness"), 0) or 0), p))
        return cls("backlight", sorted(cands)[0][2]) if cands else None

    @classmethod
    def find_keyboard(cls):
        base = os.path.join(SYS, "class/leds")
        try:
            names = sorted(os.listdir(base))
        except OSError:
            return None
        for n in names:
            if "kbd_backlight" in n:
                return cls("leds", os.path.join(base, n))
        return None

    def get(self):
        return read_int(os.path.join(self.path, "brightness"), 0)

    def fraction(self):
        return self.get() / self.max if self.max else 0

    def set(self, value, on_error=None):
        value = int(max(0, min(self.max, value)))
        try:
            self._bus = self._bus or Gio.bus_get_sync(Gio.BusType.SYSTEM, None)
        except GLib.Error:
            self._bus = None
        if self._bus is None:
            self._write_direct(value, on_error)
            return

        def done(bus, res):
            try:
                bus.call_finish(res)
            except GLib.Error:
                self._write_direct(value, on_error)

        # systemd-logind darf die Helligkeit für die aktive Sitzung ohne root setzen
        self._bus.call("org.freedesktop.login1", "/org/freedesktop/login1/session/auto",
                       "org.freedesktop.login1.Session", "SetBrightness",
                       GLib.Variant("(ssu)", (self.subsystem, self.name, value)),
                       None, Gio.DBusCallFlags.NONE, 2000, None, done)

    def _write_direct(self, value, on_error):
        try:
            with open(os.path.join(self.path, "brightness"), "w") as f:
                f.write(str(value))
        except OSError as exc:
            if on_error:
                on_error(exc)


class PowerProfiles:
    CANDIDATES = (("org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles"),
                  ("net.hadess.PowerProfiles", "/net/hadess/PowerProfiles"))

    def __init__(self):
        self.proxy = None
        for name, path in self.CANDIDATES:
            try:
                p = Gio.DBusProxy.new_for_bus_sync(Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None,
                                                   name, path, name, None)
            except GLib.Error:
                continue
            if p.get_name_owner() or p.get_cached_property("ActiveProfile") is not None:
                self.proxy, self.name, self.path = p, name, path
                break

    @property
    def available(self):
        return self.proxy is not None

    def profiles(self):
        v = self.proxy.get_cached_property("Profiles") if self.proxy else None
        return [p.get("Profile") for p in v.unpack()] if v else []

    def active(self):
        v = self.proxy.get_cached_property("ActiveProfile") if self.proxy else None
        return v.unpack() if v else None

    def set_active(self, profile, on_error=None):
        def done(proxy, res):
            try:
                proxy.call_finish(res)
            except GLib.Error as exc:
                if on_error:
                    on_error(exc)
        self.proxy.call("org.freedesktop.DBus.Properties.Set",
                        GLib.Variant("(ssv)", (self.name, "ActiveProfile", GLib.Variant("s", profile))),
                        Gio.DBusCallFlags.NONE, 3000, None, done)


def system_info():
    osr = {}
    for ln in (read("/etc/os-release", "") or "").splitlines():
        k, _, v = ln.partition("=")
        osr[k] = v.strip('"')
    product = read(os.path.join(SYS, "class/dmi/id/product_name"), "") or ""
    up = read("/proc/uptime", "0").split()[0]
    return {
        "distro": osr.get("PRETTY_NAME", "Linux"),
        "kernel": os.uname().release,
        "product": product,
        "model": MODEL_NAMES.get(product, product or "Unbekanntes Gerät"),
        "uptime": float(up),
    }


# --------------------------------------------------------------------------- Farben & Zeichnen

def accent_rgba():
    sm = Adw.StyleManager.get_default()
    if hasattr(sm, "get_accent_color_rgba"):
        return sm.get_accent_color_rgba()
    c = Gdk.RGBA()
    c.parse("#3584e4")
    return c


LEVELS = {  # (hell, dunkel) aus der GNOME-Palette
    "ok": ("#26a269", "#33d17a"), "warn": ("#c88800", "#f6d32d"),
    "hot": ("#e66100", "#ffa348"), "crit": ("#e01b24", "#f66151"), "accent": (None, None),
}


def level_rgba(level):
    if level == "accent":
        return accent_rgba()
    light, dark = LEVELS[level]
    c = Gdk.RGBA()
    c.parse(dark if Adw.StyleManager.get_default().get_dark() else light)
    return c


def level_for(value, warn, hot, crit):
    if value is None:
        return "accent"
    return "crit" if value >= crit else "hot" if value >= hot else "warn" if value >= warn else "ok"


def fg_color(widget):
    try:
        return widget.get_color()
    except AttributeError:
        c = Gdk.RGBA()
        c.parse("#888888")
        return c


class Gauge(Gtk.Overlay):
    """Ringanzeige mit großer Zahl in der Mitte."""

    def __init__(self, unit="", size=128, line=11):
        super().__init__(halign=Gtk.Align.CENTER)
        self.frac, self.level, self.line = 0.0, "accent", line
        self.area = Gtk.DrawingArea(content_width=size, content_height=size)
        self.area.set_draw_func(self._draw)
        self.set_child(self.area)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
        self.value_label = Gtk.Label(label="–", css_classes=["gauge-value", "numeric"])
        self.unit_label = Gtk.Label(label=unit, css_classes=["gauge-unit"])
        box.append(self.value_label)
        box.append(self.unit_label)
        self.add_overlay(box)

    def update(self, frac, text, level="accent", unit=None):
        self.frac = 0.0 if frac is None else max(0.0, min(1.0, frac))
        self.level = level
        self.value_label.set_label(text)
        if unit is not None:
            self.unit_label.set_label(unit)
        self.area.queue_draw()

    def _draw(self, area, cr, w, h):
        r = min(w, h) / 2 - self.line / 2 - 2
        cx, cy = w / 2, h / 2
        start, sweep = math.radians(135), math.radians(270)
        fg = fg_color(area)
        cr.set_line_width(self.line)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.10)
        cr.arc(cx, cy, r, start, start + sweep)
        cr.stroke()
        if self.frac > 0.003:
            c = level_rgba(self.level)
            cr.set_source_rgba(c.red, c.green, c.blue, 1)
            cr.arc(cx, cy, r, start, start + sweep * self.frac)
            cr.stroke()


class HistoryGraph(Gtk.DrawingArea):
    def __init__(self, lo, hi, height=130):
        super().__init__(content_height=height, hexpand=True)
        self.lo, self.hi = lo, hi
        self.data = deque(maxlen=HISTORY_LEN)
        self.set_draw_func(self._draw)

    def push(self, v):
        if v is not None:
            self.data.append(v)
            self.queue_draw()

    def _draw(self, area, cr, w, h):
        fg = fg_color(area)
        pad = 4
        cr.set_line_width(1)
        for i in range(1, 4):
            y = round(h * i / 4) + 0.5
            cr.set_source_rgba(fg.red, fg.green, fg.blue, 0.07)
            cr.move_to(0, y)
            cr.line_to(w, y)
            cr.stroke()
        if len(self.data) < 2:
            return
        step = w / (HISTORY_LEN - 1)
        x0 = w - (len(self.data) - 1) * step
        span = self.hi - self.lo

        def y_of(v):
            f = max(0.0, min(1.0, (v - self.lo) / span))
            return h - pad - f * (h - 2 * pad)

        pts = [(x0 + i * step, y_of(v)) for i, v in enumerate(self.data)]
        c = accent_rgba()
        cr.move_to(pts[0][0], h)
        for x, y in pts:
            cr.line_to(x, y)
        cr.line_to(pts[-1][0], h)
        cr.close_path()
        grad = cairo.LinearGradient(0, 0, 0, h)
        grad.add_color_stop_rgba(0, c.red, c.green, c.blue, 0.35)
        grad.add_color_stop_rgba(1, c.red, c.green, c.blue, 0.02)
        cr.set_source(grad)
        cr.fill()
        cr.set_line_width(2)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_source_rgba(c.red, c.green, c.blue, 1)
        cr.move_to(*pts[0])
        for p in pts[1:]:
            cr.line_to(*p)
        cr.stroke()
        x, y = pts[-1]
        cr.arc(x - 1, y, 3.5, 0, 2 * math.pi)
        cr.fill()


def card(*children, css=("card", "stat-card"), spacing=8):
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=spacing, css_classes=list(css))
    for ch in children:
        box.append(ch)
    return box


def value_label(text="–"):
    return Gtk.Label(label=text, css_classes=["numeric", "dim-label"], valign=Gtk.Align.CENTER)


def info_row(title, subtitle=None, icon=None):
    row = Adw.ActionRow(title=title)
    row.set_use_markup(False)
    if subtitle:
        row.set_subtitle(subtitle)
    if icon:
        row.add_prefix(Gtk.Image(icon_name=icon))
    lbl = value_label()
    lbl.set_selectable(True)
    row.add_suffix(lbl)
    row.value = lbl
    return row


def scrolled_clamp(child, max_size=1040):
    clamp = Adw.Clamp(maximum_size=max_size, tightening_threshold=700, child=child)
    return Gtk.ScrolledWindow(child=clamp, hscrollbar_policy=Gtk.PolicyType.NEVER, vexpand=True)


# --------------------------------------------------------------------------- Seiten

class OverviewPage:
    def __init__(self, win):
        self.win = win
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18,
                        margin_top=24, margin_bottom=24, margin_start=18, margin_end=18)

        self.model_label = Gtk.Label(css_classes=["title-1"], xalign=0, wrap=True)
        self.sub_label = Gtk.Label(css_classes=["dim-label"], xalign=0, wrap=True)
        head = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        head.append(self.model_label)
        head.append(self.sub_label)
        outer.append(head)

        flow = Gtk.FlowBox(selection_mode=Gtk.SelectionMode.NONE, homogeneous=True,
                           max_children_per_line=5, min_children_per_line=2,
                           column_spacing=12, row_spacing=12)
        self.gauges = {}
        for key, title, unit in (("temp", "CPU-Temperatur", "°C"), ("fan", "Lüfter", "U/min"),
                                 ("cpu", "CPU-Last", "%"), ("mem", "Arbeitsspeicher", "%"),
                                 ("bat", "Akku", "%")):
            g = Gauge(unit)
            t = Gtk.Label(label=title, css_classes=["card-title"])
            s = Gtk.Label(label="", css_classes=["caption", "dim-label"], ellipsize=3, max_width_chars=22)
            box = card(t, g, s)
            child = Gtk.FlowBoxChild(child=box, focusable=False)
            flow.append(child)
            self.gauges[key] = (g, s)
        outer.append(flow)

        graphs = Gtk.Box(spacing=12, homogeneous=True)
        self.temp_graph = HistoryGraph(30, 100)
        self.load_graph = HistoryGraph(0, 100)
        self.temp_now = Gtk.Label(css_classes=["numeric", "dim-label"], hexpand=True, xalign=1)
        self.load_now = Gtk.Label(css_classes=["numeric", "dim-label"], hexpand=True, xalign=1)
        for title, graph, now in (("Temperaturverlauf", self.temp_graph, self.temp_now),
                                  ("Lastverlauf", self.load_graph, self.load_now)):
            top = Gtk.Box()
            top.append(Gtk.Label(label=title, css_classes=["card-title"], xalign=0))
            top.append(now)
            foot = Gtk.Label(label="letzte 3 Minuten", css_classes=["caption", "dim-label"], xalign=0)
            graphs.append(card(top, graph, foot))
        outer.append(graphs)

        self.top_group = Adw.PreferencesGroup(title="Wer heizt gerade?",
                                              description="Die drei Prozesse mit der höchsten CPU-Last")
        self.top_rows = []
        for _ in range(3):
            row = info_row("–")
            self.top_rows.append(row)
            self.top_group.add(row)
        outer.append(self.top_group)

        self.widget = scrolled_clamp(outer)

    def update(self, d):
        info = d["sys"]
        self.model_label.set_label(info["model"])
        self.sub_label.set_label(f"{info['distro']}  ·  Kernel {info['kernel']}  ·  "
                                 f"läuft seit {human_duration(info['uptime'])}")

        t = d["cpu_temp"]
        g, s = self.gauges["temp"]
        g.update(None if t is None else (t - 30) / 70, "–" if t is None else f"{t:.0f}",
                 level_for(t, 70, 82, 92))
        s.set_label("kein Sensor" if t is None else ("Alles entspannt" if t < 70 else
                    "Warm" if t < 82 else "Heiß" if t < 92 else "Sehr heiß"))
        self.temp_graph.push(t)
        self.temp_now.set_label("" if t is None else f"{num(t)} °C")

        g, s = self.gauges["fan"]
        fans = d["fans"]
        if fans:
            rpm = sum(f["rpm"] for f in fans) / len(fans)
            lo = min((f["min"] or 0) for f in fans)
            hi = max((f["max"] or 6000) for f in fans)
            frac = (rpm - lo) / (hi - lo) if hi > lo else 0
            g.update(frac, f"{rpm:,.0f}".replace(",", "."), level_for(frac * 100, 45, 70, 90))
            s.set_label(f"{len(fans)} Lüfter" + (" · Leerlauf" if frac < 0.08 else ""))
        else:
            g.update(None, "–")
            s.set_label("kein Lüftersensor")

        cpu = d["cpu"]
        g, s = self.gauges["cpu"]
        g.update(cpu["total"] / 100, f"{cpu['total']:.0f}", level_for(cpu["total"], 60, 80, 95))
        s.set_label(f"{num(cpu['ghz'], 2)} GHz Ø · {len(cpu['cores'])} Threads" if cpu["ghz"]
                    else f"{len(cpu['cores'])} Threads")
        self.load_graph.push(cpu["total"])
        self.load_now.set_label(f"{num(cpu['total'])} %")

        m = d["mem"]
        g, s = self.gauges["mem"]
        g.update(m["pct"] / 100, f"{m['pct']:.0f}", level_for(m["pct"], 70, 85, 95))
        s.set_label(f"{human_bytes(m['used'])} von {human_bytes(m['total'])}")

        b = d["bat"]
        g, s = self.gauges["bat"]
        if b.get("present") and b.get("capacity") is not None:
            cap = b["capacity"]
            g.update(cap / 100, f"{cap}", level_for(100 - cap, 70, 80, 90))
            extra = f" · {num(b['power_w'])} W" if b.get("power_w") else ""
            s.set_label(b["status"] + extra)
        else:
            g.update(None, "–")
            s.set_label("Kein Akku gefunden")

        top = sorted(d["procs"], key=lambda p: p["cpu"], reverse=True)[:3]
        for row, p in zip(self.top_rows, top):
            row.set_title(p["name"])
            row.set_subtitle(f"PID {p['pid']} · {human_bytes(p['rss'])} RAM")
            row.value.set_label(f"{num(p['cpu'])} %")


class BatteryPage:
    def __init__(self, win):
        page = Adw.PreferencesPage()
        hero = Adw.PreferencesGroup()
        hb = Gtk.Box(spacing=12, homogeneous=True)
        self.health_g = Gauge("% Gesundheit", size=150, line=13)
        self.charge_g = Gauge("% geladen", size=150, line=13)
        self.health_caption = Gtk.Label(css_classes=["caption", "dim-label"], wrap=True, justify=2)
        self.charge_caption = Gtk.Label(css_classes=["caption", "dim-label"], wrap=True, justify=2)
        hb.append(card(Gtk.Label(label="Akku-Gesundheit", css_classes=["card-title"]),
                       self.health_g, self.health_caption))
        hb.append(card(Gtk.Label(label="Ladestand", css_classes=["card-title"]),
                       self.charge_g, self.charge_caption))
        hero.add(hb)
        page.add(hero)

        g1 = Adw.PreferencesGroup(title="Zustand")
        self.r_status = info_row("Status", icon="battery-level-80-symbolic")
        self.r_ac = info_row("Netzteil")
        self.r_power = info_row("Leistungsaufnahme")
        self.r_time = info_row("Restzeit (geschätzt)")
        self.r_volt = info_row("Spannung")
        for r in (self.r_status, self.r_ac, self.r_power, self.r_time, self.r_volt):
            g1.add(r)
        page.add(g1)

        g2 = Adw.PreferencesGroup(title="Verschleiß",
                                  description=f"Apple nennt für MacBooks ab 2010 {APPLE_CYCLE_LIMIT} Ladezyklen "
                                              "als Richtwert, unter etwa 80 % Gesundheit lohnt ein Akkutausch.")
        self.r_cycles = info_row("Ladezyklen")
        self.r_now = info_row("Aktuelle Ladung")
        self.r_full = info_row("Volle Kapazität heute")
        self.r_design = info_row("Kapazität ab Werk")
        for r in (self.r_cycles, self.r_now, self.r_full, self.r_design):
            g2.add(r)
        page.add(g2)

        g3 = Adw.PreferencesGroup(title="Hardware")
        self.r_maker = info_row("Hersteller")
        self.r_model = info_row("Modell")
        self.r_tech = info_row("Technologie")
        for r in (self.r_maker, self.r_model, self.r_tech):
            g3.add(r)
        page.add(g3)
        self.widget = page

    def update(self, d):
        b = d["bat"]
        if not b.get("present"):
            self.health_g.update(None, "–")
            self.charge_g.update(None, "–")
            self.health_caption.set_label("Kein Akku gefunden")
            return
        h = b.get("health")
        self.health_g.update(None if h is None else h / 100, "–" if h is None else f"{h:.0f}",
                             level_for(100 - (h or 100), 15, 20, 35))
        if h is None:
            self.health_caption.set_label("Kapazitätswerte nicht verfügbar")
        elif h >= 80:
            self.health_caption.set_label("Guter Zustand")
        elif h >= 65:
            self.health_caption.set_label("Spürbar gealtert, Tausch empfehlenswert")
        else:
            self.health_caption.set_label("Stark gealtert, Tausch dringend empfohlen")
        cap = b.get("capacity")
        self.charge_g.update(None if cap is None else cap / 100, "–" if cap is None else f"{cap}",
                             level_for(100 - (cap or 0), 70, 80, 90))
        self.charge_caption.set_label(b["status"])

        self.r_status.value.set_label(b["status"])
        self.r_ac.value.set_label("Angeschlossen" if b["ac_online"] else "Nicht angeschlossen")
        self.r_power.value.set_label(f"{num(b['power_w'])} W" if b.get("power_w") is not None else "–")
        self.r_time.value.set_label(
            (("bis voll: " if b["status_raw"] == "Charging" else "") + human_duration(b["time_left"]))
            if b.get("time_left") else "–")
        self.r_volt.value.set_label(f"{num(b['voltage'], 2)} V" if b.get("voltage") else "–")
        cyc = b.get("cycles")
        if cyc:
            self.r_cycles.value.set_label(f"{cyc} von {APPLE_CYCLE_LIMIT}")
        else:
            self.r_cycles.value.set_label("vom Akku nicht gemeldet")
        for row, key in ((self.r_now, "now_wh"), (self.r_full, "full_wh"), (self.r_design, "design_wh")):
            v = b.get(key)
            row.value.set_label(f"{num(v)} Wh" if v is not None else "–")
        self.r_maker.value.set_label(b.get("manufacturer") or "–")
        self.r_model.value.set_label(b.get("model") or "–")
        self.r_tech.value.set_label(b.get("technology") or "–")


class ThermalPage:
    def __init__(self, win):
        self.win = win
        self.page = Adw.PreferencesPage()
        self.fan_group = Adw.PreferencesGroup(
            title="Lüfter",
            description="Nur Anzeige. Lüftersteuerung braucht root und übernimmt bei Bedarf der SMC selbst.")
        self.page.add(self.fan_group)
        self.temp_group = Adw.PreferencesGroup(title="Temperaturen")
        self.page.add(self.temp_group)

        warn = Adw.PreferencesGroup(title="Hitzewarnung",
                                    description="Desktop-Benachrichtigung, solange MacPilot läuft")
        self.sw_warn = Adw.SwitchRow(title="Bei hoher CPU-Temperatur warnen")
        self.sw_warn.set_active(win.config["heat_warning"])
        self.sw_warn.connect("notify::active", self._on_warn)
        self.sp_thr = Adw.SpinRow.new_with_range(70, 100, 1)
        self.sp_thr.set_title("Schwelle in °C")
        self.sp_thr.set_value(win.config["heat_threshold"])
        self.sp_thr.connect("notify::value", self._on_thr)
        warn.add(self.sw_warn)
        warn.add(self.sp_thr)
        self.page.add(warn)

        self.fan_rows, self.temp_rows = None, {}
        self.widget = self.page

    def _on_warn(self, sw, _p):
        self.win.config["heat_warning"] = sw.get_active()
        save_config(self.win.config)

    def _on_thr(self, sp, _p):
        self.win.config["heat_threshold"] = int(sp.get_value())
        save_config(self.win.config)

    def update(self, d):
        fans, temps = d["fans"], d["temps"]
        if self.fan_rows is None or set(self.fan_rows) != {f["key"] for f in fans} | ({"_none"} if not fans else set()):
            for row, _bar, _lbl in (self.fan_rows or {}).values():
                self.fan_group.remove(row)
            self.fan_rows = {}
            for i, f in enumerate(fans):
                row = Adw.ActionRow(title=Hwmon.pretty_fan(f, i, len(fans)))
                row.add_prefix(Gtk.Image(icon_name="macpilot-fan-symbolic"))
                bar = Gtk.LevelBar(min_value=0, max_value=1, valign=Gtk.Align.CENTER, width_request=180)
                for name in ("low", "high", "full"):
                    bar.remove_offset_value(name)
                lbl = value_label()
                lbl.set_width_chars(11)
                lbl.set_xalign(1)
                row.add_suffix(bar)
                row.add_suffix(lbl)
                self.fan_group.add(row)
                self.fan_rows[f["key"]] = (row, bar, lbl)
            if not fans:
                row = Adw.ActionRow(title="Keine Lüftersensoren gefunden",
                                    subtitle="Ist das Kernelmodul applesmc geladen?")
                self.fan_group.add(row)
                self.fan_rows["_none"] = (row, None, None)
        for f in fans:
            row, bar, lbl = self.fan_rows[f["key"]]
            lo, hi = f["min"] or 0, f["max"] or 6000
            bar.set_value(max(0, min(1, (f["rpm"] - lo) / (hi - lo))) if hi > lo else 0)
            lbl.set_label(f"{f['rpm']:,} U/min".replace(",", "."))
            if f["min"] and f["max"]:
                row.set_subtitle(f"Bereich {f['min']:,} bis {f['max']:,} U/min".replace(",", "."))

        temps = sorted(temps, key=lambda t: (t["chip"] != "coretemp", t["chip"] != "applesmc",
                                             not t["label"].startswith("Package"), Hwmon.pretty_temp(t)[0]))
        keys = [t["key"] for t in temps]
        if list(self.temp_rows) != keys:
            for row, _lbl in self.temp_rows.values():
                self.temp_group.remove(row)
            self.temp_rows = {}
            for t in temps:
                title, sub = Hwmon.pretty_temp(t)
                row = Adw.ActionRow(title=title, subtitle=sub)
                row.set_use_markup(False)
                lbl = Gtk.Label(css_classes=["numeric", "temp-value"], valign=Gtk.Align.CENTER)
                row.add_suffix(lbl)
                self.temp_group.add(row)
                self.temp_rows[t["key"]] = (row, lbl)
        for t in temps:
            _row, lbl = self.temp_rows[t["key"]]
            lbl.set_label(f"{num(t['c'])} °C")
            for c in ("lvl-ok", "lvl-warn", "lvl-hot", "lvl-crit"):
                lbl.remove_css_class(c)
            lbl.add_css_class("lvl-" + level_for(t["c"], 65, 80, 92))
        self.temp_group.set_description(f"{len(temps)} Sensoren aktiv" if temps else
                                        "Keine Temperatursensoren gefunden")


class ControlsPage:
    def __init__(self, win):
        self.win = win
        page = Adw.PreferencesPage()
        self._last_user = {}
        self._updating = False

        g = Adw.PreferencesGroup(title="Beleuchtung",
                                 description="Wird über systemd-logind gesetzt, ganz ohne root-Rechte")
        self.lights = []
        for title, icon, dev in (("Bildschirm", "display-brightness-symbolic", Backlight.find_display()),
                                 ("Tastatur", "keyboard-brightness-symbolic", Backlight.find_keyboard())):
            row = Adw.ActionRow(title=title)
            row.add_prefix(Gtk.Image(icon_name=icon))
            if dev and dev.max:
                scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
                scale.set_draw_value(False)
                scale.set_size_request(300, -1)
                scale.set_valign(Gtk.Align.CENTER)
                pct = value_label()
                pct.set_width_chars(5)
                pct.set_xalign(1)
                row.add_suffix(scale)
                row.add_suffix(pct)
                row.set_subtitle(dev.name)
                scale.connect("value-changed", self._on_scale, dev, pct)
                self.lights.append((dev, scale, pct))
            else:
                row.set_subtitle("Nicht gefunden")
            g.add(row)
        page.add(g)

        g2 = Adw.PreferencesGroup(title="Energie")
        self.pp = PowerProfiles()
        self.pp_buttons = {}
        row = Adw.ActionRow(title="Energieprofil")
        row.add_prefix(Gtk.Image(icon_name="power-profile-balanced-symbolic"))
        if self.pp.available and self.pp.profiles():
            box = Gtk.Box(css_classes=["linked"], valign=Gtk.Align.CENTER)
            first = None
            for p in self.pp.profiles():
                b = Gtk.ToggleButton(label=PROFILE_DE.get(p, p))
                if first:
                    b.set_group(first)
                first = first or b
                b.connect("toggled", self._on_profile, p)
                box.append(b)
                self.pp_buttons[p] = b
            row.add_suffix(box)
            row.set_subtitle("power-profiles-daemon")
            self.pp.proxy.connect("g-properties-changed", lambda *_: self._sync_profile())
            self._sync_profile()
        else:
            row.set_subtitle("power-profiles-daemon läuft nicht (oder TLP ist aktiv)")
        g2.add(row)

        self.sw_awake = Adw.SwitchRow(title="Wach bleiben",
                                      subtitle="Verhindert Bildschirmsperre und Ruhezustand, solange aktiv")
        self.sw_awake.add_prefix(Gtk.Image(icon_name="macpilot-coffee-symbolic"))
        self.sw_awake.connect("notify::active", self._on_awake)
        self._cookie = 0
        g2.add(self.sw_awake)
        page.add(g2)
        self.widget = page

    def _on_scale(self, scale, dev, pct):
        pct.set_label(f"{scale.get_value():.0f} %")
        if self._updating:
            return
        self._last_user[dev.name] = time.monotonic()
        value = round(scale.get_value() / 100 * dev.max)
        if dev.subsystem == "backlight":
            value = max(value, 1)  # nie ganz schwarz
        dev.set(value, on_error=lambda e: self.win.toast(f"Helligkeit konnte nicht gesetzt werden: {e}"))

    def _on_profile(self, button, profile):
        if button.get_active() and not self._updating and self.pp.active() != profile:
            self.pp.set_active(profile, on_error=lambda e: self.win.toast(f"Profilwechsel fehlgeschlagen: {e.message}"))

    def _sync_profile(self):
        self._updating = True
        act = self.pp.active()
        if act in self.pp_buttons:
            self.pp_buttons[act].set_active(True)
        self._updating = False

    def _on_awake(self, sw, _p):
        app = self.win.get_application()
        if sw.get_active() and not self._cookie:
            self._cookie = app.inhibit(self.win, Gtk.ApplicationInhibitFlags.IDLE |
                                       Gtk.ApplicationInhibitFlags.SUSPEND, "MacPilot: Wach bleiben")
            self.win.toast("Dein Mac bleibt wach, bis du den Schalter wieder ausschaltest")
        elif not sw.get_active() and self._cookie:
            app.uninhibit(self._cookie)
            self._cookie = 0

    def update(self, _d):
        self._updating = True
        for dev, scale, pct in self.lights:
            if time.monotonic() - self._last_user.get(dev.name, 0) > 1.5:
                scale.set_value(dev.fraction() * 100)
                pct.set_label(f"{scale.get_value():.0f} %")
        self._updating = False


class ProcessPage:
    ROWS = 15

    def __init__(self, win):
        self.win = win
        self.sort = "cpu"
        page = Adw.PreferencesPage()
        self.group = Adw.PreferencesGroup(title="Prozesse",
                                          description="CPU-Anteil an der Gesamtleistung aller Kerne")
        sw = Gtk.Box(css_classes=["linked"], valign=Gtk.Align.CENTER)
        b_cpu = Gtk.ToggleButton(label="CPU", active=True)
        b_mem = Gtk.ToggleButton(label="RAM", group=b_cpu)
        b_cpu.connect("toggled", lambda b: b.get_active() and self._set_sort("cpu"))
        b_mem.connect("toggled", lambda b: b.get_active() and self._set_sort("rss"))
        sw.append(b_cpu)
        sw.append(b_mem)
        self.group.set_header_suffix(sw)
        self.rows = []
        for _ in range(self.ROWS):
            row = Adw.ActionRow(title="–")
            row.set_use_markup(False)
            lbl = value_label()
            lbl.set_width_chars(9)
            lbl.set_xalign(1)
            btn = Gtk.Button(icon_name="macpilot-stop-symbolic", valign=Gtk.Align.CENTER,
                             css_classes=["flat", "circular"], tooltip_text="Prozess beenden")
            row.add_suffix(lbl)
            row.add_suffix(btn)
            row.proc = None
            btn.connect("clicked", self._ask_kill, row)
            row.value, row.btn = lbl, btn
            self.group.add(row)
            self.rows.append(row)
        page.add(self.group)
        self.widget = page
        self._last = []

    def _set_sort(self, key):
        self.sort = key
        self._render()

    def update(self, d):
        self._last = d["procs"]
        self._render()

    def _render(self):
        procs = sorted(self._last, key=lambda p: p[self.sort], reverse=True)[:self.ROWS]
        for row, p in zip(self.rows, procs):
            row.proc = p
            row.set_visible(True)
            row.set_title(p["name"])
            row.set_subtitle(f"PID {p['pid']} · {human_bytes(p['rss'])} RAM"
                             if self.sort == "cpu" else f"PID {p['pid']} · {num(p['cpu'])} % CPU")
            row.value.set_label(f"{num(p['cpu'])} %" if self.sort == "cpu" else human_bytes(p["rss"]))
            row.btn.set_sensitive(p["own"])
            row.btn.set_tooltip_text("Prozess beenden" if p["own"] else "Gehört einem anderen Benutzer")
        for row in self.rows[len(procs):]:
            row.set_visible(False)

    def _ask_kill(self, _btn, row):
        p = row.proc
        if not p:
            return
        heading = f"„{p['name']}“ beenden?"
        body = f"PID {p['pid']} bekommt ein SIGTERM. Ungespeicherte Daten in diesem Programm können verloren gehen."
        dlg_cls = getattr(Adw, "AlertDialog", None)
        if dlg_cls:
            dlg = dlg_cls(heading=heading, body=body)
        else:
            dlg = Adw.MessageDialog(transient_for=self.win, heading=heading, body=body)
        dlg.add_response("cancel", "Abbrechen")
        dlg.add_response("kill", "Beenden")
        dlg.set_response_appearance("kill", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")
        dlg.connect("response", self._on_kill_response, p)
        if dlg_cls:
            dlg.present(self.win)
        else:
            dlg.present()

    def _on_kill_response(self, _dlg, response, p):
        if response != "kill":
            return
        try:
            os.kill(p["pid"], signal.SIGTERM)
            self.win.toast(f"{p['name']} (PID {p['pid']}) wurde beendet")
        except ProcessLookupError:
            self.win.toast("Der Prozess läuft schon nicht mehr")
        except PermissionError:
            self.win.toast("Keine Berechtigung, der Prozess gehört einem anderen Benutzer")


class MaintenancePage:
    PKG_CACHE = "/var/cache/pacman/pkg"
    JOURNAL = "/var/log/journal"

    def __init__(self, win):
        self.win = win
        page = Adw.PreferencesPage()

        self.disk_group = Adw.PreferencesGroup(title="Speicherplatz")
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", css_classes=["flat"],
                             tooltip_text="Neu berechnen", valign=Gtk.Align.CENTER)
        refresh.connect("clicked", lambda *_: self.refresh())
        self.disk_group.set_header_suffix(refresh)
        self.disk_rows = []
        page.add(self.disk_group)

        g = Adw.PreferencesGroup(title="Aufräumen",
                                 description="Aktionen mit Schild-Symbol fragen über polkit nach deinem Passwort")
        self.r_cache = self._action_row("Paket-Cache", "macpilot-package-symbolic",
                                        "Alte Versionen löschen", self._clean_cache)
        self.r_cache_un = self._action_row("Cache deinstallierter Pakete", "macpilot-package-symbolic",
                                           "Entfernen", self._clean_cache_uninstalled)
        self.r_journal = self._action_row("System-Journal", "macpilot-journal-symbolic",
                                          "Auf 200 MB kürzen", self._vacuum_journal)
        self.r_thumbs = self._action_row("Vorschaubilder-Cache", "macpilot-image-symbolic",
                                         "Leeren", self._clear_thumbs, privileged=False)
        for r in (self.r_cache, self.r_cache_un, self.r_journal, self.r_thumbs):
            g.add(r)
        page.add(g)

        g2 = Adw.PreferencesGroup(title="Verwaiste Pakete",
                                  description="Als Abhängigkeit installiert, aber von nichts mehr benötigt. "
                                              "Bitte vor dem Entfernen die Liste prüfen.")
        self.orphans = Adw.ExpanderRow(title="Wird ermittelt …")
        self.orphans.add_prefix(Gtk.Image(icon_name="macpilot-package-symbolic"))
        copy = Gtk.Button(label="Befehl kopieren", valign=Gtk.Align.CENTER, css_classes=["flat"])
        copy.connect("clicked", self._copy_orphan_cmd)
        self.orphans.add_suffix(copy)
        self._orphan_children = []
        g2.add(self.orphans)
        page.add(g2)

        self.widget = page
        self._loaded = False

    def _action_row(self, title, icon, label, cb, privileged=True):
        row = Adw.ActionRow(title=title, subtitle="Wird berechnet …")
        row.add_prefix(Gtk.Image(icon_name=icon))
        btn = Gtk.Button(valign=Gtk.Align.CENTER, css_classes=["pill-small"])
        content = Gtk.Box(spacing=6)
        if privileged:
            content.append(Gtk.Image(icon_name="macpilot-shield-symbolic"))
        content.append(Gtk.Label(label=label))
        btn.set_child(content)
        btn.connect("clicked", lambda *_: cb())
        row.add_suffix(btn)
        row.btn = btn
        return row

    def ensure_loaded(self):
        if not self._loaded:
            self._loaded = True
            self.refresh()

    def refresh(self):
        self._refresh_disks()
        pacman = shutil.which("pacman") is not None
        paccache = shutil.which("paccache") is not None

        def sizes():
            out = {}
            if os.path.isdir(self.PKG_CACHE):
                files = [f for f in os.listdir(self.PKG_CACHE) if ".pkg.tar" in f and not f.endswith(".sig")]
                out["cache"] = (dir_size(self.PKG_CACHE), len(files))
            out["journal"] = dir_size(self.JOURNAL) if os.path.isdir(self.JOURNAL) else None
            thumbs = os.path.join(GLib.get_user_cache_dir(), "thumbnails")
            out["thumbs"] = dir_size(thumbs) if os.path.isdir(thumbs) else 0
            out["orphans"] = None
            if pacman:
                r = subprocess.run(["pacman", "-Qdtq"], capture_output=True, text=True)
                out["orphans"] = [ln for ln in r.stdout.splitlines() if ln.strip()]
            return out

        def done(out):
            if isinstance(out, Exception):
                self.win.toast(f"Fehler beim Berechnen: {out}")
                return
            if "cache" in out:
                size, count = out["cache"]
                self.r_cache.set_subtitle(f"{human_bytes(size)} in {count} Paketdateien")
                self.r_cache_un.set_subtitle("Pakete, die gar nicht mehr installiert sind")
            else:
                self.r_cache.set_subtitle("Kein pacman-Cache gefunden")
                self.r_cache_un.set_subtitle("Kein pacman-Cache gefunden")
            if not paccache:
                hint = "Benötigt pacman-contrib (offizielles Repo)"
                self.r_cache.set_subtitle(self.r_cache.get_subtitle() + f" · {hint}")
                self.r_cache_un.set_subtitle(hint)
            for r in (self.r_cache, self.r_cache_un):
                r.btn.set_sensitive(paccache and "cache" in out)
            j = out["journal"]
            self.r_journal.set_subtitle(f"{human_bytes(j)} Protokolle" if j is not None else "Kein persistentes Journal")
            self.r_journal.btn.set_sensitive(j is not None and shutil.which("journalctl") is not None)
            self.r_thumbs.set_subtitle(human_bytes(out["thumbs"]))
            self.r_thumbs.btn.set_sensitive(out["thumbs"] > 0)

            for ch in self._orphan_children:
                self.orphans.remove(ch)
            self._orphan_children = []
            orph = out["orphans"]
            if orph is None:
                self.orphans.set_title("pacman nicht gefunden")
                self.orphans.set_enable_expansion(False)
            elif not orph:
                self.orphans.set_title("Keine verwaisten Pakete")
                self.orphans.set_subtitle("Alles sauber")
                self.orphans.set_enable_expansion(False)
            else:
                self.orphans.set_enable_expansion(True)
                self.orphans.set_title(f"{len(orph)} verwaiste Pakete")
                self.orphans.set_subtitle("Aufklappen für die Liste")
                for name in orph[:200]:
                    r = Adw.ActionRow(title=name)
                    r.set_use_markup(False)
                    self.orphans.add_row(r)
                    self._orphan_children.append(r)
            self._orphans = orph or []

        run_in_thread(sizes, done)

    def _refresh_disks(self):
        for r in self.disk_rows:
            self.disk_group.remove(r)
        self.disk_rows = []
        seen = set()
        for title, path in (("System", "/"), ("Persönlicher Ordner", GLib.get_home_dir())):
            try:
                st = os.statvfs(path)
                dev = os.stat(path).st_dev
            except OSError:
                continue
            if dev in seen:
                continue
            seen.add(dev)
            total, free = st.f_blocks * st.f_frsize, st.f_bavail * st.f_frsize
            used = total - st.f_bfree * st.f_frsize
            row = Adw.ActionRow(title=title, subtitle=f"{human_bytes(free)} frei von {human_bytes(total)}")
            row.add_prefix(Gtk.Image(icon_name="drive-harddisk-symbolic"))
            bar = Gtk.LevelBar(min_value=0, max_value=1, value=used / total if total else 0,
                               valign=Gtk.Align.CENTER, width_request=200)
            bar.add_offset_value("low", 0.75)
            bar.add_offset_value("high", 0.9)
            bar.add_offset_value("full", 1.0)
            row.add_suffix(bar)
            pct = value_label(f"{used / total * 100:.0f} %" if total else "–")
            pct.set_width_chars(5)
            pct.set_xalign(1)
            row.add_suffix(pct)
            self.disk_group.add(row)
            self.disk_rows.append(row)

    def _run(self, argv, ok_msg, btn=None):
        try:
            proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
        except GLib.Error as exc:
            self.win.toast(f"Start fehlgeschlagen: {exc.message}")
            return
        if btn:
            btn.set_sensitive(False)

        def done(p, res):
            try:
                _ok, out, _err = p.communicate_utf8_finish(res)
            except GLib.Error as exc:
                self.win.toast(f"Fehler: {exc.message}")
                return
            code = p.get_exit_status()
            if code == 0:
                self.win.toast(ok_msg)
            elif code in (126, 127) and argv[0] == "pkexec":
                self.win.toast("Abgebrochen oder nicht berechtigt")
            else:
                last = (out or "").strip().splitlines()[-1:] or [f"Exit-Code {code}"]
                self.win.toast(f"Fehlgeschlagen: {last[0]}")
            self.refresh()

        proc.communicate_utf8_async(None, None, done)

    def _clean_cache(self):
        self._run(["pkexec", "paccache", "-rk2"], "Paket-Cache aufgeräumt, je Paket bleiben 2 Versionen",
                  self.r_cache.btn)

    def _clean_cache_uninstalled(self):
        self._run(["pkexec", "paccache", "-ruk0"], "Cache deinstallierter Pakete geleert", self.r_cache_un.btn)

    def _vacuum_journal(self):
        self._run(["pkexec", "journalctl", "--vacuum-size=200M"], "Journal auf 200 MB gekürzt",
                  self.r_journal.btn)

    def _clear_thumbs(self):
        path = os.path.join(GLib.get_user_cache_dir(), "thumbnails")

        def work():
            shutil.rmtree(path, ignore_errors=True)
            return True

        run_in_thread(work, lambda _r: (self.win.toast("Vorschaubilder gelöscht, sie entstehen bei Bedarf neu"),
                                        self.refresh()))

    def _copy_orphan_cmd(self, _btn):
        cmd = "sudo pacman -Rns $(pacman -Qdtq)"
        Gdk.Display.get_default().get_clipboard().set(cmd)
        self.win.toast(f"Kopiert: {cmd}")


# --------------------------------------------------------------------------- Fenster & App

CSS = """
.stat-card { padding: 16px 14px 14px 14px; }
.card-title { font-weight: 700; font-size: 0.92em; opacity: 0.8; }
.gauge-value { font-size: 23pt; font-weight: 800; }
.gauge-unit { font-size: 0.82em; opacity: 0.6; margin-top: -2px; }
.temp-value { font-weight: 700; }
.lvl-ok { color: @success_color; }
.lvl-warn { color: @warning_color; }
.lvl-hot { color: mix(@warning_color, @error_color, 0.5); }
.lvl-crit { color: @error_color; }
.pill-small { border-radius: 9999px; padding: 4px 14px; }
flowboxchild { padding: 0; }
"""


class MainWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=APP_NAME, default_width=1020, default_height=760)
        self.set_size_request(520, 480)
        self.config = load_config()
        self._last_heat_note = 0

        self.toasts = Adw.ToastOverlay()
        self.stack = Adw.ViewStack()
        self.toasts.set_child(self.stack)

        self.pages = {
            "overview": OverviewPage(self),
            "battery": BatteryPage(self),
            "thermal": ThermalPage(self),
            "controls": ControlsPage(self),
            "processes": ProcessPage(self),
            "maintenance": MaintenancePage(self),
        }
        for key, title, icon in (("overview", "Übersicht", "macpilot-gauge-symbolic"),
                                 ("battery", "Akku", "macpilot-battery-symbolic"),
                                 ("thermal", "Thermik", "macpilot-thermo-symbolic"),
                                 ("controls", "Steuerung", "macpilot-sliders-symbolic"),
                                 ("processes", "Prozesse", "macpilot-list-symbolic"),
                                 ("maintenance", "Wartung", "macpilot-broom-symbolic")):
            self.stack.add_titled_with_icon(self.pages[key].widget, key, title, icon)
        self.stack.connect("notify::visible-child-name", self._on_page)

        header = Adw.HeaderBar()
        self.switcher = Adw.ViewSwitcher(stack=self.stack, policy=Adw.ViewSwitcherPolicy.WIDE)
        header.set_title_widget(self.switcher)
        menu = Gio.Menu()
        menu.append("Über MacPilot", "app.about")
        menu.append("Beenden", "app.quit")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu,
                                       tooltip_text="Hauptmenü", primary=True))
        self.header = header

        self.switcher_bar = Adw.ViewSwitcherBar(stack=self.stack)
        tv = Adw.ToolbarView()
        tv.add_top_bar(header)
        tv.set_content(self.toasts)
        tv.add_bottom_bar(self.switcher_bar)
        self.set_content(tv)

        if hasattr(Adw, "Breakpoint"):
            bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 760sp"))
            bp.connect("apply", lambda *_: (header.set_title_widget(Adw.WindowTitle(title=APP_NAME)),
                                            self.switcher_bar.set_reveal(True)))
            bp.connect("unapply", lambda *_: (header.set_title_widget(self.switcher),
                                              self.switcher_bar.set_reveal(False)))
            self.add_breakpoint(bp)

        self.battery = Battery()
        self.cpu = CpuSampler()
        self.procs = ProcSampler()
        self.cpu.sample()
        self.procs.sample()
        GLib.timeout_add(400, self._tick_once)
        self._timer = GLib.timeout_add_seconds(TICK_SECONDS, self._tick)
        self.connect("close-request", self._on_close)

    def toast(self, text):
        t = Adw.Toast(title=GLib.markup_escape_text(text), timeout=4)
        self.toasts.add_toast(t)

    def _on_page(self, *_):
        if self.stack.get_visible_child_name() == "maintenance":
            self.pages["maintenance"].ensure_loaded()

    def _on_close(self, *_):
        if self._timer:
            GLib.source_remove(self._timer)
            self._timer = 0
        return False

    def collect(self):
        temps, fans = Hwmon.scan()
        return {
            "sys": system_info(), "temps": temps, "fans": fans, "cpu_temp": Hwmon.cpu_temp(temps),
            "cpu": self.cpu.sample(), "mem": memory_info(), "bat": self.battery.snapshot(),
            "procs": self.procs.sample(),
        }

    def _tick_once(self):
        self._tick()
        return False

    def _tick(self):
        d = self.collect()
        for key in ("overview", "battery", "thermal", "controls", "processes"):
            try:
                self.pages[key].update(d)
            except Exception as exc:  # noqa: BLE001 – eine kaputte Seite soll nicht alles stoppen
                print(f"[MacPilot] Fehler auf Seite {key}: {exc!r}", file=sys.stderr)
        self._heat_check(d["cpu_temp"])
        return True

    def _heat_check(self, t):
        cfg = self.config
        if not cfg["heat_warning"] or t is None or t < cfg["heat_threshold"]:
            return
        if time.monotonic() - self._last_heat_note < 300:
            return
        self._last_heat_note = time.monotonic()
        n = Gio.Notification.new(f"CPU bei {t:.0f} °C")
        n.set_body("Dein MacBook wird gerade sehr heiß. Ein Blick in die Prozessliste zeigt, wer schuld ist.")
        n.set_priority(Gio.NotificationPriority.HIGH)
        n.set_default_action("app.show-processes")
        self.get_application().send_notification("macpilot-heat", n)


class MacPilotApp(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.DEFAULT_FLAGS
                         if hasattr(Gio.ApplicationFlags, "DEFAULT_FLAGS") else Gio.ApplicationFlags.FLAGS_NONE)
        GLib.set_application_name(APP_NAME)
        self.win = None
        for name, cb, accels in (("quit", lambda *_: self.quit(), ["<primary>q"]),
                                 ("about", self._about, []),
                                 ("show-processes", self._show_processes, [])):
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.add_action(act)
            if accels:
                self.set_accels_for_action(f"app.{name}", accels)

    def do_startup(self):
        Adw.Application.do_startup(self)
        provider = Gtk.CssProvider()
        if hasattr(provider, "load_from_string"):
            provider.load_from_string(CSS)
        else:
            provider.load_from_data(CSS.encode())
        display = Gdk.Display.get_default()
        Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        theme = Gtk.IconTheme.get_for_display(display)
        for d in (os.path.join(HERE, "icons"), os.path.join(GLib.get_user_data_dir(), "macpilot", "icons")):
            if os.path.isdir(d):
                theme.add_search_path(d)

    def do_activate(self):
        if not self.win:
            self.win = MainWindow(self)
        self.win.present()

    def _show_processes(self, *_):
        self.activate()
        self.win.stack.set_visible_child_name("processes")

    def _about(self, *_):
        kw = dict(application_name=APP_NAME, application_icon=APP_ID, version=VERSION,
                  developer_name="Frankie & Claudia",
                  comments="Systemzentrale für dein MacBook Pro unter Linux: Akku, Thermik, Lüfter, "
                           "Helligkeit, Energieprofile, Prozesse und Systempflege.",
                  license_type=Gtk.License.MIT_X11)
        if hasattr(Adw, "AboutDialog"):
            Adw.AboutDialog(**kw).present(self.win)
        else:
            Adw.AboutWindow(transient_for=self.win, **kw).present()


def diagnose():
    print(f"{APP_NAME} {VERSION} – Diagnose (sysfs: {SYS})\n")
    info = system_info()
    print(f"Gerät:   {info['model']}  [{info['product']}]")
    print(f"System:  {info['distro']}, Kernel {info['kernel']}")
    print(f"libadwaita {Adw.get_major_version()}.{Adw.get_minor_version()}, "
          f"GTK {Gtk.get_major_version()}.{Gtk.get_minor_version()}\n")
    b = Battery()
    print(f"Akku:    {b.path or 'nicht gefunden'}")
    if b.path:
        s = b.snapshot()
        print(f"         {s.get('capacity')} %, {s.get('status')}, Gesundheit "
              f"{s['health']:.1f} %, Zyklen {s.get('cycles')}" if s.get("health") else f"         {s}")
    temps, fans = Hwmon.scan()
    print(f"\nTemperatursensoren: {len(temps)}")
    for t in temps:
        title, sub = Hwmon.pretty_temp(t)
        print(f"  {t['c']:6.1f} °C  {title} ({sub})")
    print(f"\nLüfter: {len(fans)}")
    for i, f in enumerate(fans):
        print(f"  {f['rpm']:5d} U/min  {Hwmon.pretty_fan(f, i, len(fans))}  (min {f['min']}, max {f['max']})")
    d, k = Backlight.find_display(), Backlight.find_keyboard()
    print(f"\nBildschirm-Backlight: {d.path if d else 'nicht gefunden'}")
    print(f"Tastatur-Backlight:   {k.path if k else 'nicht gefunden'}")
    pp = PowerProfiles()
    print(f"Energieprofile:       {pp.profiles() if pp.available else 'power-profiles-daemon nicht erreichbar'}"
          f"{'  aktiv: ' + str(pp.active()) if pp.available else ''}")


def main():
    if "--diagnose" in sys.argv:
        diagnose()
        return 0
    if "--version" in sys.argv:
        print(f"{APP_NAME} {VERSION}")
        return 0
    app = MacPilotApp()
    return app.run([a for a in sys.argv if not a.startswith("--diagnose")])


if __name__ == "__main__":
    sys.exit(main())
