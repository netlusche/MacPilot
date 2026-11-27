#!/usr/bin/env bash
# MacPilot installieren (nur für deinen Benutzer, ohne root, ohne AUR)
#   ./install.sh              installieren oder aktualisieren
#   ./install.sh --uninstall  wieder entfernen
set -euo pipefail

APP_ID="de.frankie.MacPilot"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="${XDG_DATA_HOME:-$HOME/.local/share}"
BIN="$HOME/.local/bin"
TARGET="$DATA/macpilot"
DESKTOP="$DATA/applications/$APP_ID.desktop"
ICON="$DATA/icons/hicolor/scalable/apps/$APP_ID.svg"

refresh_caches() {
    command -v gtk-update-icon-cache >/dev/null && gtk-update-icon-cache -q -f -t "$DATA/icons/hicolor" 2>/dev/null || true
    command -v update-desktop-database >/dev/null && update-desktop-database -q "$DATA/applications" 2>/dev/null || true
}

if [[ "${1:-}" == "--uninstall" ]]; then
    rm -rf "$TARGET" "$BIN/macpilot" "$DESKTOP" "$ICON"
    refresh_caches
    echo "MacPilot wurde entfernt. Deine Einstellungen liegen noch in ~/.config/macpilot (darfst du löschen)."
    exit 0
fi

echo "→ Prüfe Abhängigkeiten …"
if ! python3 - <<'PY' 2>/dev/null
import gi
gi.require_version("Gtk", "4.0"); gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
import cairo
assert (Adw.get_major_version(), Adw.get_minor_version()) >= (1, 4)
PY
then
    echo
    echo "Es fehlen Pakete (alle aus den offiziellen Repos). Bitte einmal ausführen:"
    echo
    echo "    sudo pacman -S --needed python python-gobject python-cairo gtk4 libadwaita"
    echo
    echo "und danach ./install.sh erneut starten."
    exit 1
fi

echo "→ Kopiere Programmdateien nach $TARGET"
mkdir -p "$TARGET" "$BIN" "$(dirname "$DESKTOP")" "$(dirname "$ICON")"
install -m755 "$SRC/macpilot.py" "$TARGET/macpilot.py"
rm -rf "$TARGET/icons"
cp -r "$SRC/icons" "$TARGET/icons"
install -m644 "$SRC/$APP_ID.svg" "$ICON"
ln -sf "$TARGET/macpilot.py" "$BIN/macpilot"

echo "→ Lege Starter im App-Menü an"
cat > "$DESKTOP" <<DESK
[Desktop Entry]
Type=Application
Name=MacPilot
GenericName=Systemzentrale
Comment=Akku, Temperaturen, Lüfter, Helligkeit und Systempflege für dein MacBook
Exec=$TARGET/macpilot.py
Icon=$APP_ID
Terminal=false
Categories=System;Monitor;GTK;
Keywords=Akku;Battery;Temperatur;Lüfter;Fan;Helligkeit;Prozesse;Cache;
StartupNotify=true
StartupWMClass=$APP_ID
DESK

refresh_caches

echo
echo "✓ Fertig. Starte MacPilot über das App-Menü (Super-Taste, »MacPilot« tippen)"
echo "  oder im Terminal mit: $TARGET/macpilot.py"
command -v paccache >/dev/null || echo "  Tipp: Für das Aufräumen des Paket-Caches: sudo pacman -S --needed pacman-contrib"
