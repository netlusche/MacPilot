<p align="center">
  <img src="de.frankie.MacPilot.svg" width="112" alt="MacPilot-Icon">
</p>

<h1 align="center">MacPilot</h1>

<p align="center">
  <b>Die Systemzentrale für dein MacBook Pro unter Linux.</b><br>
  Akku-Gesundheit, Temperaturen, Lüfter, Helligkeit, Energieprofile, Prozesse und Systempflege,<br>
  in einer nativen GNOME-App. Ohne WebApp, ohne AUR, ohne root.
</p>

<p align="center">
  <img alt="Version 1.0.0" src="https://img.shields.io/badge/Version-1.0.0-2ec27e">
  <img alt="Lizenz MIT" src="https://img.shields.io/badge/Lizenz-MIT-3584e4">
  <img alt="Linux" src="https://img.shields.io/badge/Plattform-Linux-555?logo=linux&logoColor=white">
  <img alt="GTK 4" src="https://img.shields.io/badge/GTK-4-4a86cf?logo=gtk&logoColor=white">
  <img alt="libadwaita 1.4+" src="https://img.shields.io/badge/libadwaita-1.4%2B-9141ac">
  <img alt="Python 3.10+" src="https://img.shields.io/badge/Python-3.10%2B-3776ab?logo=python&logoColor=white">
  <img alt="Kein AUR nötig" src="https://img.shields.io/badge/AUR-nicht%20n%C3%B6tig-26a269">
</p>

<p align="center">
  <img src="docs/screenshots/uebersicht-hell.png" width="860" alt="MacPilot, Übersicht">
</p>

---

## Inhalt

- [Warum MacPilot?](#warum-macpilot)
- [Features](#features)
- [Screenshots](#screenshots)
- [Voraussetzungen](#voraussetzungen)
- [Installation](#installation)
- [Aktualisieren und Deinstallieren](#aktualisieren-und-deinstallieren)
- [Bedienung](#bedienung)
- [Berechtigungen und Datenschutz](#berechtigungen-und-datenschutz)
- [So funktioniert es](#so-funktioniert-es)
- [Fehlerbehebung](#fehlerbehebung)
- [Projektstruktur](#projektstruktur)
- [Bekannte Grenzen](#bekannte-grenzen)
- [Lizenz](#lizenz)

## Warum MacPilot?

Ein MacBook Pro von 2015 läuft unter Linux hervorragend, aber vieles, was macOS selbstverständlich anzeigt, steckt unter Linux verstreut in `/sys`: Akkuverschleiß, Ladezyklen, die SMC-Sensoren, die Drehzahl beider Lüfter. MacPilot holt all das in **eine aufgeräumte Oberfläche** im GNOME-Stil, ergänzt um die Schalter, die man im Alltag wirklich braucht.

Dabei gelten drei Regeln:

1. **Nur offizielle Pakete.** Python, GTK4 und libadwaita aus den Manjaro/Arch-Repos, kein AUR, kein pip, kein Flatpak.
2. **Kein root im Alltag.** Helligkeit und Energieprofile laufen über die regulären Systemdienste. Nur Aufräumaktionen fragen über polkit nach deinem Passwort.
3. **Eine Datei, kein Build.** Die ganze App ist ein einzelnes Python-Skript, installiert nur in deinem Home-Verzeichnis.

## Features

### 📊 Übersicht
- Fünf Ringanzeigen auf einen Blick: **CPU-Temperatur, Lüfter, CPU-Last, Arbeitsspeicher, Akku**
- Farbskala von Grün über Gelb und Orange bis Rot, je nach Zustand
- **Verlaufsgraphen** für Temperatur und Last über die letzten 3 Minuten
- **„Wer heizt gerade?“**: die drei Prozesse mit der höchsten CPU-Last
- Modellname (z. B. *MacBook Pro (Retina, 15", Mid 2015)*), Distribution, Kernel und Laufzeit

### 🔋 Akku
- **Akku-Gesundheit** als Verhältnis von heutiger zu Werkskapazität, mit Einschätzung
- **Ladezyklen** im Vergleich zu Apples Richtwert von 1000 Zyklen
- Aktuelle **Leistungsaufnahme in Watt**, geschätzte **Restzeit** (bzw. Zeit bis voll), Spannung
- Kapazitäten in Wh: aktuell, voll und ab Werk
- Hersteller, Modell und Zelltechnologie

### 🌡️ Thermik
- **Beide Lüfter** mit Drehzahl, Min-/Max-Bereich und Auslastungsbalken
- **Alle Temperatursensoren**: CPU-Paket und Kerne (`coretemp`) plus die SMC-Sensoren (`applesmc`) mit deutschen Klartextnamen wie *Handballenauflage*, *SSD*, *WLAN-Modul* oder *Plattform-Controller*
- Farbige Werte je nach Temperaturbereich
- **Hitzewarnung** als Desktop-Benachrichtigung, Schwelle frei einstellbar (70 bis 100 °C), höchstens alle 5 Minuten

### 🎚️ Steuerung
- **Bildschirmhelligkeit** und **Tastaturbeleuchtung** per Schieberegler, über `systemd-logind`, ganz ohne root
- **Energieprofil** wechseln: *Sparen*, *Ausgewogen*, *Leistung* (über `power-profiles-daemon`)
- **„Wach bleiben“**: verhindert Bildschirmsperre und Ruhezustand, solange der Schalter an ist

### 📋 Prozesse
- **Top 15** nach CPU-Anteil oder RAM-Verbrauch, live sortiert
- Eigene Prozesse mit **Sicherheitsabfrage beenden** (SIGTERM), fremde Prozesse bleiben gesperrt
- Kernel-Threads werden ausgeblendet, damit die Liste übersichtlich bleibt

### 🧹 Wartung
- **Speicherplatz** von System und Home-Verzeichnis
- **Paket-Cache aufräumen**: alte Versionen löschen (2 bleiben erhalten) oder Cache deinstallierter Pakete leeren (`paccache`)
- **System-Journal** auf 200 MB kürzen
- **Vorschaubilder-Cache** leeren
- **Verwaiste Pakete** anzeigen, mit Befehl zum Kopieren. MacPilot entfernt hier bewusst nichts automatisch.

### ✨ Rundherum
- Hell- und Dunkelmodus, folgt automatisch der Systemeinstellung (ab libadwaita 1.6 auch deiner Akzentfarbe)
- **Responsives Layout**: in schmalen Fenstern wandert die Navigation nach unten
- Komplett deutsche Oberfläche mit deutschen Zahlenformaten
- Diagnosemodus für die Kommandozeile

## Screenshots

| Akku | Thermik |
|:---:|:---:|
| <img src="docs/screenshots/akku-hell.png" alt="Akku" width="420"> | <img src="docs/screenshots/thermik-dunkel.png" alt="Thermik" width="420"> |
| **Steuerung** | **Prozesse** |
| <img src="docs/screenshots/steuerung-dunkel.png" alt="Steuerung" width="420"> | <img src="docs/screenshots/prozesse-hell.png" alt="Prozesse" width="420"> |
| **Wartung** | **Übersicht im Dunkelmodus** |
| <img src="docs/screenshots/wartung-hell.png" alt="Wartung" width="420"> | <img src="docs/screenshots/uebersicht-dunkel.png" alt="Übersicht dunkel" width="420"> |

<sub>Die Screenshots stammen aus einem Testlauf mit simulierten Sensordaten eines MacBook Pro (Retina, 15", Mid 2015).</sub>

## Voraussetzungen

| | |
|---|---|
| **Hardware** | Gebaut für das MacBook Pro (Retina, 2015). Andere Intel-Macs und Linux-Notebooks funktionieren weitgehend, Mac-spezifische Teile (SMC-Sensoren, Lüfter) fehlen dann. |
| **System** | Manjaro oder Arch Linux mit systemd. Entwickelt für GNOME, läuft aber auch unter anderen Desktops. |
| **Pakete** | `python`, `python-gobject`, `python-cairo`, `gtk4`, `libadwaita` (≥ 1.4) |
| **Optional** | `pacman-contrib` für die Paket-Cache-Funktion, `power-profiles-daemon` für Energieprofile (unter Manjaro GNOME Standard) |
| **Kernel** | Modul `applesmc` für Lüfter und SMC-Sensoren, `coretemp` für die CPU-Kerne (beide normalerweise automatisch geladen) |

## Installation

**1. Abhängigkeiten installieren** (alles aus den offiziellen Repos, auf GNOME meist schon vorhanden):

```bash
sudo pacman -S --needed git python python-gobject python-cairo gtk4 libadwaita pacman-contrib
```

**2. Repository holen und installieren:**

```bash
git clone https://github.com/netlusche/MacPilot.git
cd MacPilot
./install.sh
```

Das war's. **MacPilot** erscheint jetzt im App-Menü (Super-Taste drücken, „MacPilot“ tippen).

<details>
<summary><b>Was macht <code>install.sh</code> genau?</b></summary>

Der Installer prüft zuerst, ob alle Python-Bindings vorhanden sind, und legt dann nur Dateien in deinem Home-Verzeichnis an:

| Ziel | Inhalt |
|---|---|
| `~/.local/share/macpilot/` | Programm (`macpilot.py`) und Symbole |
| `~/.local/bin/macpilot` | Verknüpfung zum Start aus dem Terminal |
| `~/.local/share/applications/de.frankie.MacPilot.desktop` | Eintrag im App-Menü |
| `~/.local/share/icons/hicolor/scalable/apps/` | App-Icon |

Es wird nichts systemweit verändert und kein `sudo` benötigt.
</details>

<details>
<summary><b>Ohne Installation ausprobieren</b></summary>

```bash
python3 macpilot.py
```

Die App läuft direkt aus dem geklonten Ordner, nur der Eintrag im App-Menü fehlt dann.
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

Deine Einstellungen (Hitzewarnung, Schwelle) liegen in `~/.config/macpilot/config.json` und bleiben beim Deinstallieren erhalten.

## Bedienung

| Aktion | Wie |
|---|---|
| Seite wechseln | Reiter oben in der Titelleiste (bzw. unten bei schmalem Fenster) |
| Beenden | <kbd>Strg</kbd> + <kbd>Q</kbd> oder Hauptmenü → *Beenden* |
| Prozessliste nach RAM sortieren | Schalter *CPU / RAM* auf der Seite *Prozesse* |
| Hitzewarnung einstellen | Seite *Thermik* → *Hitzewarnung* |
| Diagnose im Terminal | `macpilot --diagnose` |
| Version anzeigen | `macpilot --version` |

Die Werte werden alle 2 Sekunden aktualisiert.

## Berechtigungen und Datenschutz

MacPilot **liest** nur lokale Systemdateien und **sendet keine Daten**: kein Netzwerkzugriff, keine Telemetrie.

| Funktion | Benötigt | Mechanismus |
|---|---|---|
| Sensoren, Akku, Prozesse anzeigen | nichts | Lesen aus `/sys` und `/proc` |
| Helligkeit ändern | nichts | `org.freedesktop.login1.Session.SetBrightness` (nur für die aktive Sitzung) |
| Energieprofil wechseln | nichts | D-Bus-Schnittstelle von `power-profiles-daemon` |
| Wach bleiben | nichts | GTK-Inhibit über die GNOME-Sitzung |
| Eigenen Prozess beenden | nichts | `SIGTERM`, nur für eigene Prozesse |
| Vorschaubilder leeren | nichts | löscht `~/.cache/thumbnails` |
| Paket-Cache, Journal | **Passwort** | `pkexec paccache …` bzw. `pkexec journalctl --vacuum-size=200M` |

## So funktioniert es

| Bereich | Datenquelle |
|---|---|
| Akku | `/sys/class/power_supply/BAT*` (Energie- oder Ladungswerte, Zyklen, Spannung, Strom) |
| Temperaturen, Lüfter | `/sys/class/hwmon/*` (`applesmc`, `coretemp` und weitere) |
| CPU-Last, Prozesse | `/proc/stat`, `/proc/<pid>/stat` |
| CPU-Takt | `/sys/devices/system/cpu/cpu*/cpufreq/scaling_cur_freq` |
| Arbeitsspeicher | `/proc/meminfo` |
| Helligkeit | `/sys/class/backlight/*`, `/sys/class/leds/*kbd_backlight*` |
| Modell | `/sys/class/dmi/id/product_name` |

Technisch ist MacPilot eine einzelne Python-Datei mit [PyGObject](https://pygobject.gnome.org/), [GTK 4](https://www.gtk.org/) und [libadwaita](https://gnome.pages.gitlab.gnome.org/libadwaita/). Ringanzeigen und Graphen werden mit Cairo gezeichnet, die Symbole sind eigene, an Adwaita angelehnte SVGs.

## Fehlerbehebung

Erster Schritt ist immer der Diagnosemodus. Er zeigt, was MacPilot auf deinem System findet:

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
<summary><b>Energieprofil wird nicht angezeigt</b></summary>

`power-profiles-daemon` läuft nicht. Prüfen mit:

```bash
systemctl status power-profiles-daemon
```

Läuft stattdessen TLP, ist das gewollt: beide Dienste schließen sich gegenseitig aus.
</details>

<details>
<summary><b>Helligkeit lässt sich nicht ändern</b></summary>

`systemd-logind` erlaubt das nur aus der **aktiven grafischen Sitzung** heraus. Aus einer SSH-Sitzung oder einem anderen Benutzerkonto funktioniert es nicht.
</details>

<details>
<summary><b>„Paket-Cache“-Knöpfe sind ausgegraut</b></summary>

Es fehlt `paccache` aus `pacman-contrib`:

```bash
sudo pacman -S --needed pacman-contrib
```
</details>

<details>
<summary><b>Installer meldet fehlende Pakete</b></summary>

```bash
sudo pacman -S --needed python python-gobject python-cairo gtk4 libadwaita
```

Danach `./install.sh` erneut ausführen.
</details>

## Projektstruktur

```
MacPilot/
├── macpilot.py                   # die komplette App
├── install.sh                    # Installer / Deinstaller (nur ~/.local)
├── de.frankie.MacPilot.svg       # App-Icon
├── icons/hicolor/scalable/actions/
│   └── macpilot-*-symbolic.svg   # eigene Symbolic-Icons
├── docs/screenshots/             # Bilder für dieses README
├── LICENSE
└── README.md
```

## Bekannte Grenzen

- **Lüftersteuerung ist nur Anzeige.** Das Setzen von Drehzahlen erfordert root und übernimmt ohnehin der SMC.
- **SMC-Sensornamen sind Näherungen.** Apple dokumentiert die Schlüssel nicht offiziell, die Namen stammen aus Community-Quellen. Unbekannte Sensoren erscheinen mit ihrem Schlüssel.
- **Ladeschwelle (z. B. Laden bis 80 %)** wird derzeit nicht unterstützt.
- **Hitzewarnungen** gibt es nur, solange MacPilot läuft.
- Getestet mit libadwaita 1.5 und GTK 4.14, ausgelegt für libadwaita 1.4 und neuer.

## Lizenz

[MIT](LICENSE). Mach damit, was du möchtest.

<p align="center"><sub>Gebaut mit GTK 4, libadwaita und einer Portion Liebe für alte MacBooks.</sub></p>
