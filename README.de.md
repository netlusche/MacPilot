<p align="center">
  <img src="de.frankie.MacPilot.svg" width="112" alt="MacPilot-Icon">
</p>

<h1 align="center">MacPilot</h1>

<p align="center">
  <b>Die Systemzentrale für Intel-MacBooks bis 2015 unter Linux.</b><br>
  Akku-Gesundheit, Temperaturen, Lüfter, Speicher, Netzwerk, Helligkeit, Energieprofile, Prozesse und Systempflege,<br>
  in einer nativen GNOME-App. Ohne WebApp, ohne AUR, ohne root, auf Deutsch und Englisch.
</p>

<p align="center">
  <a href="README.md">🇬🇧 English version</a>
</p>

<p align="center">
  <img alt="Version 1.2.0" src="https://img.shields.io/badge/Version-1.2.0-2ec27e">
  <img alt="Lizenz MIT" src="https://img.shields.io/badge/Lizenz-MIT-3584e4">
  <img alt="Intel-MacBooks bis 2015" src="https://img.shields.io/badge/Hardware-Intel--MacBooks%20%E2%89%A4%202015-555?logo=apple&logoColor=white">
  <img alt="Linux" src="https://img.shields.io/badge/Plattform-Linux-555?logo=linux&logoColor=white">
  <img alt="GTK 4" src="https://img.shields.io/badge/GTK-4-4a86cf?logo=gtk&logoColor=white">
  <img alt="libadwaita 1.4+" src="https://img.shields.io/badge/libadwaita-1.4%2B-9141ac">
  <img alt="Sprachen Deutsch und Englisch" src="https://img.shields.io/badge/Sprachen-DE%20%7C%20EN-6b7280">
</p>

<p align="center">
  <img src="docs/screenshots/de/overview-light.png" width="860" alt="MacPilot, Übersicht">
</p>

---

## Inhalt

- [Warum MacPilot?](#warum-macpilot)
- [Unterstützte Hardware](#unterstützte-hardware)
- [Features](#features)
- [Screenshots](#screenshots)
- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
- [Aktualisieren und Deinstallieren](#aktualisieren-und-deinstallieren)
- [Bedienung](#bedienung)
- [Sprache](#sprache)
- [Berechtigungen und Datenschutz](#berechtigungen-und-datenschutz)
- [So funktioniert es](#so-funktioniert-es)
- [Fehlerbehebung](#fehlerbehebung)
- [Projektstruktur](#projektstruktur)
- [Bekannte Grenzen](#bekannte-grenzen)
- [Lizenz](#lizenz)

## Warum MacPilot?

Ältere Intel-MacBooks laufen unter Linux hervorragend, aber vieles, was macOS selbstverständlich anzeigt, steckt unter Linux verstreut in `/sys`: Akkuverschleiß, Ladezyklen, die SMC-Sensoren, die Drehzahl der Lüfter. MacPilot holt all das in **eine aufgeräumte Oberfläche** im GNOME-Stil, ergänzt um die Schalter, die man im Alltag wirklich braucht.

Dabei gelten drei Regeln:

1. **Nur offizielle Pakete.** Python, GTK 4 und libadwaita aus den Repos deiner Distribution, kein AUR, kein pip, kein Flatpak.
2. **Kein root im Alltag.** Helligkeit und Energieprofile laufen über die regulären Systemdienste. Nur Aufräumaktionen fragen über polkit nach deinem Passwort.
3. **Eine Datei, kein Build.** Die ganze App ist ein einzelnes Python-Skript, installiert nur in deinem Home-Verzeichnis.

## Unterstützte Hardware

MacPilot ist gebaut für **Intel-MacBooks bis 2015**. Sie nutzen Apples SMC-Chip, den Linux über das Kernelmodul `applesmc` ausliest. Sensoren, Lüfter und Tastaturbeleuchtung funktionieren deshalb ohne Zusatzaufwand.

| Familie | Modelle | Status |
|---|---|---|
| **MacBook Pro** | 2008 bis 2015, inklusive aller Retina-Modelle (13″, 15″, 17″) | ✅ voll unterstützt, entwickelt auf einem MacBook Pro (Retina, 15″, Mid 2015) |
| **MacBook Air** | 2010 bis 2015 (11″, 13″) | ✅ voll unterstützt |
| **MacBook** | Mid 2010 (13″), Retina 12″ Early 2015 | ✅ voll unterstützt |
| Intel-MacBooks 2016 bis 2017 | ohne T2-Chip | ⚠️ sollte weitgehend laufen, nicht getestet |
| Intel-MacBooks 2018 bis 2020 | mit T2-Chip | ⚠️ nur Akku, Prozesse, Helligkeit und Wartung. Sensoren und Lüfter brauchen ein Linux mit T2-Unterstützung ([t2linux](https://t2linux.org)) |
| Apple Silicon (M1 und neuer) | | ❌ nicht unterstützt |
| Laptops anderer Hersteller | | ⚠️ startet, Mac-spezifische Bereiche bleiben aber leer (MacPilot zeigt einen Hinweis) |

Den Modellnamen oben in der Übersicht (z. B. *MacBook Pro (Retina, 15″, Mid 2015)*) kennt MacPilot für alle Intel-MacBooks bis 2015. Andere Geräte zeigen stattdessen ihre Modellkennung.

## Features

### 📊 Übersicht
- Fünf Ringanzeigen auf einen Blick: **CPU-Temperatur, Lüfter, CPU-Last, Arbeitsspeicher, Akku**
- Farbskala von Grün über Gelb und Orange bis Rot, je nach Zustand
- **Verlaufsgraphen** für Temperatur und Last über die letzten 3 Minuten
- **„Wer heizt gerade?“**: die drei Prozesse mit der höchsten CPU-Last
- Modellname, Distribution, Kernel und Laufzeit, dazu freier Platz auf dem Systemlaufwerk und aktueller Netzwerkdurchsatz

### 🔋 Akku
- **Akku-Gesundheit** als Verhältnis von heutiger zu Werkskapazität, mit Einschätzung
- **Ladezyklen** im Vergleich zu Apples Richtwert von 1000 Zyklen
- Aktuelle **Leistungsaufnahme in Watt**, geschätzte **Restzeit** (bzw. Zeit bis voll), Spannung
- Kapazitäten in Wh: aktuell, voll und ab Werk
- Hersteller, Modell und Zelltechnologie

### 🌡️ Thermik
- **Beide Lüfter** mit Drehzahl, Min-/Max-Bereich und Auslastungsbalken
- **Alle Temperatursensoren**: CPU-Paket und Kerne (`coretemp`) plus die SMC-Sensoren (`applesmc`) mit Klartextnamen wie *Handballenauflage*, *SSD*, *WLAN-Modul* oder *Plattform-Controller*
- Farbige Werte je nach Temperaturbereich
- **Hitzewarnung** als Desktop-Benachrichtigung, Schwelle frei einstellbar (70 bis 100 °C), höchstens alle 5 Minuten

### 💾 Speicher
- **Laufwerksaktivität** live: Lese- und Schreibrate als zweifarbiger Verlauf der letzten 3 Minuten
- **Alle Dateisysteme** mit freiem Platz, Füllstandsbalken, Gerät und Dateisystemtyp (interne SSD, EFI-Partition, USB-Sticks)
- **Laufwerksgesundheit (SMART)** über udisks2, ohne root: Status, Temperatur, Betriebsstunden, defekte Sektoren, Firmware und Seriennummer
- Funktioniert mit den AHCI-SSDs der MacBook Pro 2013 bis 2015 ebenso wie mit NVMe- und SATA-Laufwerken

### 🌐 Netzwerk
- **Durchsatz** live: Empfang und Versand als Verlauf, dazu die seit Systemstart empfangene und gesendete Datenmenge
- **WLAN-Details**: Netzwerkname (SSID), Signalstärke, Frequenzband (2,4, 5 oder 6 GHz), Verbindungsgeschwindigkeit, Treiber (z. B. `brcmfmac` oder `wl`)
- **Adressen**: IPv4 und IPv6, Gateway, DNS-Server, MAC-Adresse
- **WLAN-Schalter**, um das Drahtlosnetzwerk ein- oder auszuschalten (über NetworkManager, ohne Passwort)
- Ethernet-Adapter (z. B. Thunderbolt) und VPN-Schnittstellen (WireGuard, tun) erscheinen automatisch
- Ohne NetworkManager greift MacPilot auf `ip` und `/proc/net/wireless` zurück und zeigt die Grunddaten

### 🎚️ Steuerung
- **Bildschirmhelligkeit** und **Tastaturbeleuchtung** per Schieberegler, über `systemd-logind`, ganz ohne root
- **Energieprofil** wechseln: *Sparen*, *Ausgewogen*, *Leistung* (über `power-profiles-daemon`)
- Gibt es keine Profile, erklärt MacPilot warum: TLP oder tuned ist aktiv, oder was zu installieren ist
- **„Wach bleiben“**: verhindert Bildschirmsperre und Ruhezustand, solange der Schalter an ist

### 📋 Prozesse
- **Top 15** nach CPU-Anteil oder RAM-Verbrauch, live sortiert
- Eigene Prozesse mit **Sicherheitsabfrage beenden** (SIGTERM), fremde Prozesse bleiben gesperrt
- Kernel-Threads werden ausgeblendet, damit die Liste übersichtlich bleibt

### 🧹 Wartung
Passt sich der Paketverwaltung deiner Distribution an:

| Aktion | Arch / Manjaro (pacman) | Debian / Ubuntu / Mint (apt) | Fedora (dnf) |
|---|---|---|---|
| Paket-Cache aufräumen | alte Versionen, 2 bleiben erhalten (`paccache -rk2`) | Cache leeren (`apt-get clean`) | Cache leeren (`dnf clean packages`) |
| Zweites Aufräumen | Cache deinstallierter Pakete (`paccache -ruk0`) | veraltete Pakete (`apt-get autoclean`) | – |
| Verwaiste Pakete anzeigen | `pacman -Qdtq` | Probelauf von `apt-get autoremove` | `dnf repoquery --unneeded` |

- **Verwaiste Pakete werden nur angezeigt**, mit Befehl zum Kopieren. MacPilot entfernt hier bewusst nichts automatisch. Bei apt gibt es einen zusätzlichen Hinweis, weil `autoremove` auch alte Kernel erfasst.
- **Ungenutzte Flatpak-Laufzeiten** (falls Flatpak installiert ist): zählen und mit einem Klick entfernen
- **System-Journal** auf 200 MB kürzen, **Vorschaubilder-Cache** leeren (der Speicherplatz hat jetzt einen eigenen Reiter)

### ✨ Rundherum
- **Deutsch und Englisch**, passend zur Systemsprache, umschaltbar im Hauptmenü
- Hell- und Dunkelmodus, folgt automatisch der Systemeinstellung (ab libadwaita 1.6 auch deiner Akzentfarbe)
- **Responsives Layout**: in schmaleren Fenstern wandern die acht Reiter in eine Leiste am unteren Rand
- Diagnosemodus für die Kommandozeile

## Screenshots

| Speicher | Netzwerk |
|:---:|:---:|
| <img src="docs/screenshots/de/storage-light.png" alt="Speicher" width="420"> | <img src="docs/screenshots/de/network-dark.png" alt="Netzwerk" width="420"> |
| **Akku** | **Thermik** |
| <img src="docs/screenshots/de/battery-light.png" alt="Akku" width="420"> | <img src="docs/screenshots/de/thermals-dark.png" alt="Thermik" width="420"> |
| **Steuerung** | **Prozesse** |
| <img src="docs/screenshots/de/controls-dark.png" alt="Steuerung" width="420"> | <img src="docs/screenshots/de/processes-light.png" alt="Prozesse" width="420"> |
| **Wartung** | **Übersicht im Dunkelmodus** |
| <img src="docs/screenshots/de/maintenance-light.png" alt="Wartung" width="420"> | <img src="docs/screenshots/de/overview-dark.png" alt="Übersicht dunkel" width="420"> |

<sub>Die Screenshots stammen aus einem Testlauf mit simulierten Sensordaten eines MacBook Pro (Retina, 15″, Mid 2015).</sub>

## Voraussetzungen

| | |
|---|---|
| **Hardware** | Intel-MacBook bis 2015, siehe [Unterstützte Hardware](#unterstützte-hardware) |
| **System** | Eine aktuelle Linux-Distribution mit systemd und libadwaita 1.4 oder neuer, z. B. Arch/Manjaro, Debian 13, Ubuntu 24.04, Linux Mint 22 oder Fedora 40 und neuer. Entwickelt für GNOME, läuft aber auch unter anderen Desktops. |
| **Pakete** | Python-GObject-Bindings mit Cairo, GTK 4, libadwaita |
| **Optional** | `pacman-contrib` für den Paket-Cache unter Arch/Manjaro, `power-profiles-daemon` für Energieprofile (unter Fedora `tuned-ppd`), Flatpak für das Flatpak-Aufräumen, `udisks2` für die Laufwerksgesundheit und NetworkManager für WLAN-Details und den WLAN-Schalter (beide sind auf GNOME-Desktops vorinstalliert) |
| **Kernel** | `applesmc` für Lüfter und SMC-Sensoren, `coretemp` für die CPU-Kerne (beide normalerweise automatisch geladen) |

## Installation

**1. Abhängigkeiten installieren**, passend zu deiner Distribution:

```bash
# Arch Linux / Manjaro / EndeavourOS
sudo pacman -S --needed git python python-gobject python-cairo gtk4 libadwaita pacman-contrib

# Debian 13+ / Ubuntu 24.04+ / Linux Mint 22+
sudo apt install git python3-gi python3-gi-cairo gir1.2-gtk-4.0 gir1.2-adw-1

# Fedora 40+
sudo dnf install git python3-gobject python3-cairo gtk4 libadwaita
```

Unsicher? Starte in Schritt 2 einfach `./install.sh`: Es erkennt deine Distribution und nennt den passenden Befehl, falls etwas fehlt.

**2. Repository holen und installieren:**

```bash
git clone https://github.com/netlusche/MacPilot.git
cd MacPilot
./install.sh
```

Das war's. **MacPilot** erscheint jetzt im App-Menü (Super-Taste drücken, „MacPilot“ tippen).

<details>
<summary><b>Was macht <code>install.sh</code> genau?</b></summary>

Der Installer erkennt Distribution und Sprache, prüft die Python-Bindings und die libadwaita-Version, weist auf ein fehlendes `applesmc`-Modul hin und legt nur Dateien in deinem Home-Verzeichnis an:

| Ziel | Inhalt |
|---|---|
| `~/.local/share/macpilot/` | Programm (`macpilot.py`), Symbole und Übersetzungen |
| `~/.local/bin/macpilot` | Start aus dem Terminal |
| `~/.local/share/applications/de.frankie.MacPilot.desktop` | Eintrag im App-Menü, auf Deutsch und Englisch |
| `~/.local/share/icons/hicolor/scalable/apps/` | App-Icon |

Kein `sudo`, keine systemweiten Änderungen.
</details>

<details>
<summary><b>Ohne Installation ausprobieren</b></summary>

```bash
python3 macpilot.py
```
</details>

## Aktualisieren und Deinstallieren

```bash
# Aktualisieren
cd MacPilot
git pull
./install.sh

# Deinstallieren
./install.sh --uninstall
```

Deine Einstellungen (Sprache, Hitzewarnung, Schwelle) liegen in `~/.config/macpilot/config.json` und bleiben beim Deinstallieren erhalten.

## Bedienung

| Aktion | Wie |
|---|---|
| Seite wechseln | Reiter oben in der Titelleiste (bzw. unten bei schmalerem Fenster) |
| WLAN ein- oder ausschalten | Seite *Netzwerk* → Schalter *WLAN* |
| SSD-Gesundheit prüfen | Seite *Speicher* → Laufwerk aufklappen |
| Beenden | <kbd>Strg</kbd> + <kbd>Q</kbd> oder Hauptmenü → *Beenden* |
| Prozessliste nach RAM sortieren | Schalter *CPU / RAM* auf der Seite *Prozesse* |
| Hitzewarnung einstellen | Seite *Thermik* → *Hitzewarnung* |
| Sprache wechseln | Hauptmenü → *Sprache* |
| Diagnose im Terminal | `macpilot --diagnose` |
| Version anzeigen | `macpilot --version` |

Die Werte werden alle 2 Sekunden aktualisiert.

## Sprache

MacPilot spricht **Deutsch und Englisch** und richtet sich nach deiner Systemsprache: Deutsch, wenn dein System auf Deutsch steht, sonst Englisch. Zum Umstellen öffnest du Hauptmenü → **Sprache** und wählst *Systemsprache*, *Deutsch* oder *English*. Die Änderung wirkt nach einem Neustart von MacPilot.

**Eine weitere Sprache beisteuern?** Die Übersetzungen laufen über gettext. Kopiere `po/de.po` z. B. nach `po/fr.po`, übersetze sie, starte `tools/update-translations.sh` (braucht die gettext-Werkzeuge) und öffne einen Pull Request.

## Berechtigungen und Datenschutz

MacPilot **liest** nur lokale Systeminformationen und **sendet keine Daten**: keine Verbindung ins Internet, keine Telemetrie. Der Reiter *Netzwerk* zeigt nur den Zustand deiner eigenen Verbindungen.

| Funktion | Benötigt | Mechanismus |
|---|---|---|
| Sensoren, Akku, Prozesse anzeigen | nichts | Lesen aus `/sys` und `/proc` |
| Helligkeit ändern | nichts | `org.freedesktop.login1.Session.SetBrightness` (nur für die aktive Sitzung) |
| Energieprofil wechseln | nichts | D-Bus-Schnittstelle von `power-profiles-daemon` |
| Wach bleiben | nichts | GTK-Inhibit über die Desktop-Sitzung |
| Eigenen Prozess beenden | nichts | `SIGTERM`, nur für eigene Prozesse |
| Laufwerksgesundheit (SMART) | nichts | lesende D-Bus-Schnittstelle von `udisks2` |
| Netzwerkdetails | nichts | lesende D-Bus-Schnittstelle von NetworkManager, sonst `ip` |
| WLAN-Schalter | nichts | NetworkManager-Eigenschaft `WirelessEnabled` (polkit erlaubt das der aktiven Sitzung) |
| Vorschaubilder leeren | nichts | löscht `~/.cache/thumbnails` |
| Ungenutzte Flatpak-Laufzeiten entfernen | je nach Installation | `flatpak uninstall --unused`, System-Installationen fragen über polkit |
| Paket-Cache, Journal | **Passwort** | `pkexec` mit den Befehlen aus der Wartungstabelle |

## So funktioniert es

| Bereich | Datenquelle |
|---|---|
| Akku | `/sys/class/power_supply/BAT*` (Energie- oder Ladungswerte, Zyklen, Spannung, Strom) |
| Temperaturen, Lüfter | `/sys/class/hwmon/*` (`applesmc`, `coretemp` und weitere) |
| CPU-Last, Prozesse | `/proc/stat`, `/proc/<pid>/stat` |
| CPU-Takt | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq` |
| Arbeitsspeicher | `/proc/meminfo` |
| Laufwerksaktivität | `/proc/diskstats` (nur physische Laufwerke) |
| Dateisysteme | `/proc/mounts`, `statvfs` |
| Laufwerksgesundheit | `udisks2` (`org.freedesktop.UDisks2.Drive.Ata`, `NVMe.Controller`) |
| Netzwerkdurchsatz | `/sys/class/net/*/statistics` |
| WLAN, Adressen, DNS | NetworkManager über D-Bus, ersatzweise `ip -j` und `/proc/net/wireless` |
| Helligkeit | `/sys/class/backlight/*`, `/sys/class/leds/*kbd_backlight*` |
| Modell | `/sys/class/dmi/id/product_name` |
| Distribution | `/etc/os-release` |

Die Ausgaben der Paketverwaltung liest MacPilot immer mit `LC_ALL=C`, damit das Auswerten unabhängig von der Systemsprache funktioniert.

Technisch ist MacPilot eine einzelne Python-Datei mit [PyGObject](https://pygobject.gnome.org/), [GTK 4](https://www.gtk.org/) und [libadwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/). Ringanzeigen und Graphen werden mit Cairo gezeichnet, die Symbole sind eigene, an Adwaita angelehnte SVGs.

## Fehlerbehebung

Erster Schritt ist immer der Diagnosemodus. Er zeigt, was MacPilot auf deinem System findet, inklusive Distribution, Paketverwaltung und Energie-Dienst:

```bash
macpilot --diagnose
```

<details>
<summary><b>Keine Lüfter oder SMC-Sensoren</b></summary>

Das Kernelmodul `applesmc` ist nicht geladen:

```bash
lsmod | grep applesmc || sudo modprobe applesmc
```
</details>

<details>
<summary><b>Energieprofile werden nicht angezeigt</b></summary>

MacPilot nennt den Grund direkt in der Zeile *Energieprofil*:
- **TLP ist aktiv**: Das ist gewollt, TLP und power-profiles-daemon schließen sich gegenseitig aus.
- **tuned ist aktiv** (Fedora): `tuned-ppd` installieren, dann erscheinen die Profile.
- **Nichts installiert**: MacPilot zeigt den passenden Installationsbefehl für `power-profiles-daemon`.
</details>

<details>
<summary><b>Helligkeit lässt sich nicht ändern</b></summary>

`systemd-logind` erlaubt das nur aus der **aktiven grafischen Sitzung** heraus. Aus einer SSH-Sitzung oder einem anderen Benutzerkonto funktioniert es nicht.
</details>

<details>
<summary><b>Keine Gesundheitsdaten der Laufwerke (SMART)</b></summary>

MacPilot liest die SMART-Werte über `udisks2`, das zu jeder GNOME-Installation gehört. Ob es läuft, zeigt `systemctl status udisks2`. udisks2 aktualisiert die SMART-Daten etwa alle 10 Minuten, direkt nach dem Start kann daher *noch nicht gelesen* dastehen. USB-Sticks liefern meist gar keine SMART-Daten.
</details>

<details>
<summary><b>Der WLAN-Schalter fehlt</b></summary>

Der Schalter braucht NetworkManager. Mit anderen Netzwerkdiensten (z. B. `systemd-networkd` mit `iwd`) zeigt MacPilot weiterhin Durchsatz und Adressen, kann WLAN aber nicht schalten. Ist der Schalter ausgegraut mit *Per Hardware ausgeschaltet*, blockiert rfkill das WLAN: prüfen mit `rfkill list`.
</details>

<details>
<summary><b>„Paket-Cache“-Knöpfe sind ausgegraut (Arch/Manjaro)</b></summary>

Es fehlt `paccache` aus `pacman-contrib`:

```bash
sudo pacman -S --needed pacman-contrib
```
</details>

<details>
<summary><b>Installer meldet fehlende Pakete oder eine zu alte libadwaita</b></summary>

Führe den Befehl aus, den der Installer nennt, und starte danach `./install.sh` erneut. MacPilot braucht libadwaita 1.4 oder neuer, die ältere Versionen wie Ubuntu 22.04 oder Linux Mint 21 nicht mitbringen.
</details>

## Projektstruktur

```
MacPilot/
├── macpilot.py                   # die komplette App
├── install.sh                    # Installer / Deinstaller (nur ~/.local)
├── de.frankie.MacPilot.svg       # App-Icon
├── icons/hicolor/scalable/actions/
│   └── macpilot-*-symbolic.svg   # eigene Symbolic-Icons
├── po/                           # Übersetzungsquellen (gettext)
├── locale/                       # kompilierte Übersetzungen
├── tools/update-translations.sh  # Entwicklerwerkzeug für Übersetzungen
├── docs/screenshots/             # Bilder für die READMEs (en, de)
├── CHANGELOG.md
├── LICENSE
├── README.md
└── README.de.md
```

## Bekannte Grenzen

- **Lüftersteuerung ist nur Anzeige.** Das Setzen von Drehzahlen erfordert root und übernimmt ohnehin der SMC.
- **SMC-Sensornamen sind Näherungen.** Apple dokumentiert die Schlüssel nicht offiziell, die Namen stammen aus Community-Quellen. Unbekannte Sensoren erscheinen mit ihrem Schlüssel.
- **Ladeschwelle (z. B. Laden bis 80 %)** wird nicht unterstützt.
- **Hitzewarnungen** gibt es nur, solange MacPilot läuft.
- **SMART-Selbsttests** lassen sich aus MacPilot nicht starten, es liest nur die Ergebnisse.
- Der Netzwerk-Reiter listet keine WLAN-Netze auf und verbindet sich nicht, dafür ist das GNOME-Systemmenü da.
- Getestet mit libadwaita 1.5 und GTK 4.14 unter Ubuntu 24.04 mit simulierten MacBook-Sensoren sowie simulierten NetworkManager- und udisks2-Diensten, die Versionen 1.0 und 1.1 zudem im Alltag unter Manjaro. Die Fedora-Paketnamen und der dnf-Teil sind auf Fedora selbst noch nicht getestet.

## Lizenz

[MIT](LICENSE). Mach damit, was du möchtest.

<p align="center"><sub>Gebaut mit GTK 4, libadwaita und einer Portion Liebe für alte MacBooks.</sub></p>
