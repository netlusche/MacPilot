<p align="center">
  <img src="de.frankie.MacPilot.svg" width="112" alt="MacPilot icon">
</p>

<h1 align="center">MacPilot</h1>

<p align="center">
  <b>The control center for Intel MacBooks up to 2015 running Linux.</b><br>
  Battery health, temperatures, fans, storage, network, brightness, power profiles, processes and system maintenance,<br>
  in a native GNOME app. No web app, no AUR, no root, English and German.
</p>

<p align="center">
  <a href="README.de.md">🇩🇪 Deutsche Version</a>
</p>

<p align="center">
  <img alt="Version 1.2.0" src="https://img.shields.io/badge/Version-1.2.0-2ec27e">
  <img alt="License MIT" src="https://img.shields.io/badge/License-MIT-3584e4">
  <img alt="Intel MacBooks up to 2015" src="https://img.shields.io/badge/Hardware-Intel%20MacBooks%20%E2%89%A4%202015-555?logo=apple&logoColor=white">
  <img alt="Linux" src="https://img.shields.io/badge/Platform-Linux-555?logo=linux&logoColor=white">
  <img alt="GTK 4" src="https://img.shields.io/badge/GTK-4-4a86cf?logo=gtk&logoColor=white">
  <img alt="libadwaita 1.4+" src="https://img.shields.io/badge/libadwaita-1.4%2B-9141ac">
  <img alt="Languages English and German" src="https://img.shields.io/badge/Languages-EN%20%7C%20DE-6b7280">
</p>

<p align="center">
  <img src="docs/screenshots/en/overview-light.png" width="860" alt="MacPilot overview">
</p>

---

## Contents

- [Why MacPilot?](#why-macpilot)
- [Supported hardware](#supported-hardware)
- [Features](#features)
- [Screenshots](#screenshots)
- [Requirements](#requirements)
- [Installation](#installation)
- [Updating and uninstalling](#updating-and-uninstalling)
- [Usage](#usage)
- [Language](#language)
- [Permissions and privacy](#permissions-and-privacy)
- [How it works](#how-it-works)
- [Troubleshooting](#troubleshooting)
- [Project structure](#project-structure)
- [Known limitations](#known-limitations)
- [License](#license)

## Why MacPilot?

Older Intel MacBooks run Linux wonderfully, but much of what macOS shows as a matter of course is scattered across `/sys` on Linux: battery wear, charge cycles, the SMC sensors, the speed of the fans. MacPilot brings all of that into **one tidy interface** in GNOME style, plus the switches you actually need in daily use.

Three rules apply:

1. **Official packages only.** Python, GTK 4 and libadwaita from your distribution’s repositories, no AUR, no pip, no Flatpak.
2. **No root in daily use.** Brightness and power profiles use the regular system services. Only clean-up actions ask for your password via polkit.
3. **One file, no build.** The whole app is a single Python script, installed only in your home directory.

## Supported hardware

MacPilot is built for **Intel MacBooks up to 2015**. They use Apple’s SMC chip, which Linux reads through the `applesmc` kernel module, so sensors, fans and keyboard backlight work out of the box.

| Family | Models | Status |
|---|---|---|
| **MacBook Pro** | 2008 to 2015, including all Retina models (13″, 15″, 17″) | ✅ fully supported, developed on a MacBook Pro (Retina, 15″, Mid 2015) |
| **MacBook Air** | 2010 to 2015 (11″, 13″) | ✅ fully supported |
| **MacBook** | Mid 2010 (13″), Retina 12″ Early 2015 | ✅ fully supported |
| Intel MacBooks 2016 to 2017 | without T2 chip | ⚠️ should largely work, not tested |
| Intel MacBooks 2018 to 2020 | with T2 chip | ⚠️ battery, processes, brightness and maintenance only. Sensors and fans need a T2-enabled Linux ([t2linux](https://t2linux.org)) |
| Apple Silicon (M1 and newer) | | ❌ not supported |
| Non-Apple laptops | | ⚠️ starts, but Mac-specific areas stay empty (MacPilot shows a hint) |

The model name shown at the top of the overview (e.g. *MacBook Pro (Retina, 15″, Mid 2015)*) is known for all Intel MacBooks up to 2015. Other devices show their model identifier instead.

## Features

### 📊 Overview
- Five ring gauges at a glance: **CPU temperature, fans, CPU load, memory, battery**
- Color scale from green through yellow and orange to red, depending on the state
- **History graphs** for temperature and load over the last 3 minutes
- **“What’s heating up?”**: the three processes with the highest CPU load
- Model name, distribution, kernel and uptime, plus free space on the system drive and current network throughput

### 🔋 Battery
- **Battery health** as the ratio of today’s capacity to design capacity, with an assessment
- **Charge cycles** compared to Apple’s guideline of 1000 cycles
- Current **power draw in watts**, estimated **time remaining** (or time until full), voltage
- Capacities in Wh: current, full and design
- Manufacturer, model and cell technology

### 🌡️ Thermals
- **Both fans** with speed, min/max range and a level bar
- **All temperature sensors**: CPU package and cores (`coretemp`) plus the SMC sensors (`applesmc`) with readable names such as *Palm rest*, *SSD*, *Wi-Fi module* or *Platform controller*
- Colored values depending on the temperature range
- **Heat warning** as a desktop notification, threshold adjustable (70 to 100 °C), at most every 5 minutes

### 💾 Storage
- **Drive activity** live: read and write rate as a two-line graph over the last 3 minutes
- **All file systems** with free space, usage bar, device and file system type (internal SSD, EFI partition, USB sticks)
- **Drive health (SMART)** via udisks2, without root: status, temperature, power-on hours, bad sectors, firmware and serial number
- Works with the AHCI SSDs of the MacBook Pro 2013 to 2015 as well as NVMe and SATA drives

### 🌐 Network
- **Throughput** live: download and upload as a graph, plus the data received and sent since system start
- **Wi-Fi details**: network name (SSID), signal strength, frequency band (2.4, 5 or 6 GHz), link speed, driver (e.g. `brcmfmac` or `wl`)
- **Addresses**: IPv4 and IPv6, gateway, DNS servers, MAC address
- **Wi-Fi switch** to turn the wireless network on or off (via NetworkManager, no password needed)
- Ethernet adapters (e.g. Thunderbolt) and VPN interfaces (WireGuard, tun) appear automatically
- Without NetworkManager, MacPilot falls back to `ip` and `/proc/net/wireless` with the basic data

### 🎚️ Controls
- **Screen brightness** and **keyboard backlight** with sliders, via `systemd-logind`, without root
- Switch the **power profile**: *Power Saver*, *Balanced*, *Performance* (via `power-profiles-daemon`)
- If profiles aren’t available, MacPilot tells you why: TLP or tuned is active, or what to install
- **“Stay awake”**: prevents screen lock and suspend while the switch is on

### 📋 Processes
- **Top 15** by CPU share or memory, sorted live
- **End your own processes** after a confirmation (SIGTERM), other users’ processes stay locked
- Kernel threads are hidden to keep the list tidy

### 🧹 Cleanup
Adapts to your distribution’s package manager:

| Action | Arch / Manjaro (pacman) | Debian / Ubuntu / Mint (apt) | Fedora (dnf) |
|---|---|---|---|
| Clean package cache | old versions, 2 are kept (`paccache -rk2`) | empty the cache (`apt-get clean`) | empty the cache (`dnf clean packages`) |
| Second clean-up | cache of uninstalled packages (`paccache -ruk0`) | outdated packages (`apt-get autoclean`) | – |
| Show orphaned packages | `pacman -Qdtq` | dry run of `apt-get autoremove` | `dnf repoquery --unneeded` |

- **Orphaned packages are only shown**, with a command to copy. MacPilot deliberately removes nothing automatically. With apt you get an extra warning, because `autoremove` can also remove old kernels.
- **Unused Flatpak runtimes** (if Flatpak is installed): count them and remove them with one click
- **System journal** shrink to 200 MB, **thumbnail cache** empty (storage usage now has its own tab)

### ✨ And also
- **English and German**, following your system language, switchable in the main menu
- Light and dark mode, follows the system setting (and your accent color from libadwaita 1.6 on)
- **Responsive layout**: in narrower windows the eight tabs move to a bar at the bottom
- Diagnostic mode for the command line

## Screenshots

| Storage | Network |
|:---:|:---:|
| <img src="docs/screenshots/en/storage-light.png" alt="Storage" width="420"> | <img src="docs/screenshots/en/network-dark.png" alt="Network" width="420"> |
| **Battery** | **Thermals** |
| <img src="docs/screenshots/en/battery-light.png" alt="Battery" width="420"> | <img src="docs/screenshots/en/thermals-dark.png" alt="Thermals" width="420"> |
| **Controls** | **Processes** |
| <img src="docs/screenshots/en/controls-dark.png" alt="Controls" width="420"> | <img src="docs/screenshots/en/processes-light.png" alt="Processes" width="420"> |
| **Cleanup** | **Overview in dark mode** |
| <img src="docs/screenshots/en/maintenance-light.png" alt="Cleanup" width="420"> | <img src="docs/screenshots/en/overview-dark.png" alt="Overview dark" width="420"> |

<sub>Screenshots from a test run with simulated sensor data of a MacBook Pro (Retina, 15″, Mid 2015).</sub>

## Requirements

| | |
|---|---|
| **Hardware** | Intel MacBook up to 2015, see [Supported hardware](#supported-hardware) |
| **System** | A current Linux distribution with systemd and libadwaita 1.4 or newer, for example Arch/Manjaro, Debian 13, Ubuntu 24.04, Linux Mint 22 or Fedora 40 and newer. Built for GNOME, works on other desktops too. |
| **Packages** | Python GObject bindings with Cairo, GTK 4, libadwaita |
| **Optional** | `pacman-contrib` for the package cache on Arch/Manjaro, `power-profiles-daemon` for power profiles (`tuned-ppd` on Fedora), Flatpak for the Flatpak clean-up, `udisks2` for drive health and NetworkManager for Wi-Fi details and the Wi-Fi switch (both preinstalled on GNOME desktops) |
| **Kernel** | `applesmc` for fans and SMC sensors, `coretemp` for the CPU cores (both usually loaded automatically) |

## Installation

**1. Install the dependencies** for your distribution:

```bash
# Arch Linux / Manjaro / EndeavourOS
sudo pacman -S --needed git python python-gobject python-cairo gtk4 libadwaita pacman-contrib

# Debian 13+ / Ubuntu 24.04+ / Linux Mint 22+
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1

# Fedora 40+
sudo dnf install git python3-gobject python3-cairo gtk4 libadwaita
```

Not sure? Just run `./install.sh` in step 2: it detects your distribution and prints the matching command if anything is missing.

**2. Get the repository and install:**

```bash
git clone https://github.com/netlusche/MacPilot.git
cd MacPilot
./install.sh
```

That’s it. **MacPilot** now appears in your app menu (press Super, type “MacPilot”).

<details>
<summary><b>What exactly does <code>install.sh</code> do?</b></summary>

The installer detects your distribution and language, checks the Python bindings and the libadwaita version, points out a missing `applesmc` module, and only creates files in your home directory:

| Target | Contents |
|---|---|
| `~/.local/share/macpilot/` | Program (`macpilot.py`), icons and translations |
| `~/.local/bin/macpilot` | Start from a terminal |
| `~/.local/share/applications/de.frankie.MacPilot.desktop` | App menu entry, in English and German |
| `~/.local/share/icons/hicolor/scalable/apps/` | App icon |

No `sudo`, no system-wide changes.
</details>

<details>
<summary><b>Try without installing</b></summary>

```bash
python3 macpilot.py
```
</details>

## Updating and uninstalling

```bash
# Update
cd MacPilot
git pull
./install.sh

# Uninstall
./install.sh --uninstall
```

Your settings (language, heat warning, threshold) are stored in `~/.config/macpilot/config.json` and are kept when uninstalling.

## Usage

| Action | How |
|---|---|
| Switch pages | Tabs in the header bar (at the bottom in a narrower window) |
| Turn Wi-Fi on or off | *Network* page → *Wi-Fi* switch |
| Check SSD health | *Storage* page → expand the drive |
| Quit | <kbd>Ctrl</kbd> + <kbd>Q</kbd> or main menu → *Quit* |
| Sort processes by memory | *CPU / RAM* switch on the *Processes* page |
| Set up the heat warning | *Thermals* page → *Heat warning* |
| Change language | Main menu → *Language* |
| Diagnostics in the terminal | `macpilot --diagnose` |
| Show version | `macpilot --version` |

Values are updated every 2 seconds.

## Language

MacPilot speaks **English and German** and follows your system language: German if your system is set to German, English otherwise. To choose manually, open the main menu → **Language** and pick *System Default*, *Deutsch* or *English*. The change takes effect after restarting MacPilot.

**Want to add a language?** Translations use gettext. Copy `po/de.po` to e.g. `po/fr.po`, translate it, run `tools/update-translations.sh` (needs the gettext tools) and open a pull request.

## Permissions and privacy

MacPilot only **reads** local system information and **sends no data**: it never connects to the internet, there’s no telemetry. The *Network* tab only shows the state of your own connections.

| Function | Needs | Mechanism |
|---|---|---|
| Show sensors, battery, processes | nothing | reading `/sys` and `/proc` |
| Change brightness | nothing | `org.freedesktop.login1.Session.SetBrightness` (active session only) |
| Switch power profile | nothing | D-Bus interface of `power-profiles-daemon` |
| Stay awake | nothing | GTK inhibit through the desktop session |
| End your own process | nothing | `SIGTERM`, own processes only |
| Drive health (SMART) | nothing | read-only D-Bus interface of `udisks2` |
| Network details | nothing | read-only D-Bus interface of NetworkManager, otherwise `ip` |
| Wi-Fi switch | nothing | NetworkManager property `WirelessEnabled` (polkit allows it for the active session) |
| Empty thumbnails | nothing | deletes `~/.cache/thumbnails` |
| Remove unused Flatpak runtimes | depends | `flatpak uninstall --unused`, system installations ask via polkit |
| Package cache, journal | **password** | `pkexec` with the commands from the cleanup table |

## How it works

| Area | Data source |
|---|---|
| Battery | `/sys/class/power_supply/BAT*` (energy or charge values, cycles, voltage, current) |
| Temperatures, fans | `/sys/class/hwmon/*` (`applesmc`, `coretemp` and others) |
| CPU load, processes | `/proc/stat`, `/proc/<pid>/stat` |
| CPU clock | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq` |
| Memory | `/proc/meminfo` |
| Drive activity | `/proc/diskstats` (physical drives only) |
| File systems | `/proc/mounts`, `statvfs` |
| Drive health | `udisks2` (`org.freedesktop.UDisks2.Drive.Ata`, `NVMe.Controller`) |
| Network throughput | `/sys/class/net/*/statistics` |
| Wi-Fi, addresses, DNS | NetworkManager over D-Bus, fallback `ip -j` and `/proc/net/wireless` |
| Brightness | `/sys/class/backlight/*`, `/sys/class/leds/*kbd_backlight*` |
| Model | `/sys/class/dmi/id/product_name` |
| Distribution | `/etc/os-release` |

Package manager outputs are always read with `LC_ALL=C`, so parsing works regardless of your system language.

Technically MacPilot is a single Python file with [PyGObject](https://pygobject.gnome.org/), [GTK 4](https://www.gtk.org/) and [libadwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/). Gauges and graphs are drawn with Cairo, the icons are custom SVGs in Adwaita style.

## Troubleshooting

The first step is always the diagnostic mode. It shows what MacPilot finds on your system, including distribution, package manager and power service:

```bash
macpilot --diagnose
```

<details>
<summary><b>No fans or SMC sensors</b></summary>

The `applesmc` kernel module isn’t loaded:

```bash
lsmod | grep applesmc || sudo modprobe applesmc
```
</details>

<details>
<summary><b>Power profiles are not shown</b></summary>

MacPilot shows the reason directly in the *Power profile* row:
- **TLP is active**: that’s intended, TLP and power-profiles-daemon exclude each other.
- **tuned is active** (Fedora): install `tuned-ppd`, then the profiles appear.
- **Nothing installed**: MacPilot shows the matching install command for `power-profiles-daemon`.
</details>

<details>
<summary><b>Brightness can’t be changed</b></summary>

`systemd-logind` only allows this from the **active graphical session**. It doesn’t work from an SSH session or another user account.
</details>

<details>
<summary><b>No drive health data (SMART)</b></summary>

MacPilot reads SMART values from `udisks2`, which is part of every GNOME installation. Check that it’s running with `systemctl status udisks2`. udisks2 refreshes SMART data about every 10 minutes, so right after boot the row may say *not read yet*. USB sticks usually provide no SMART data at all.
</details>

<details>
<summary><b>The Wi-Fi switch is missing</b></summary>

The switch needs NetworkManager. With other network services (e.g. `systemd-networkd` with `iwd`) MacPilot still shows throughput and addresses, but can’t switch Wi-Fi. If the switch is greyed out with *Switched off by hardware*, Wi-Fi is blocked by rfkill: check with `rfkill list`.
</details>

<details>
<summary><b>Package cache buttons are greyed out (Arch/Manjaro)</b></summary>

`paccache` from `pacman-contrib` is missing:

```bash
sudo pacman -S --needed pacman-contrib
```
</details>

<details>
<summary><b>The installer reports missing packages or an old libadwaita</b></summary>

Run the command the installer prints, then start `./install.sh` again. MacPilot needs libadwaita 1.4 or newer, which older releases such as Ubuntu 22.04 or Linux Mint 21 don’t provide.
</details>

## Project structure

```
MacPilot/
├── macpilot.py                   # the whole app
├── install.sh                    # installer / uninstaller (~/.local only)
├── de.frankie.MacPilot.svg       # app icon
├── icons/hicolor/scalable/actions/
│   └── macpilot-*-symbolic.svg   # custom symbolic icons
├── po/                           # translation sources (gettext)
├── locale/                       # compiled translations
├── tools/update-translations.sh  # developer tool for translations
├── docs/screenshots/             # images for the READMEs (en, de)
├── CHANGELOG.md
├── LICENSE
├── README.md
└── README.de.md
```

## Known limitations

- **Fan control is display only.** Setting fan speeds needs root, and the SMC handles it anyway.
- **SMC sensor names are approximations.** Apple doesn’t document the keys officially, the names come from community sources. Unknown sensors show their key.
- **Charge limit (e.g. charging to 80 %)** is not supported.
- **Heat warnings** only appear while MacPilot is running.
- **SMART self-tests** can’t be started from MacPilot, it only reads the results.
- The network tab doesn’t list or connect to Wi-Fi networks, that’s what the GNOME system menu is for.
- Tested with libadwaita 1.5 and GTK 4.14 on Ubuntu 24.04 with simulated MacBook sensors and simulated NetworkManager and udisks2 services, and versions 1.0 and 1.1 in daily use on Manjaro. The Fedora package names and the dnf code have not been tested on Fedora itself yet.

## License

[MIT](LICENSE). Do whatever you like with it.

<p align="center"><sub>Built with GTK 4, libadwaita and a soft spot for old MacBooks.</sub></p>
