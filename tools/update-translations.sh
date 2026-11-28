#!/usr/bin/env bash
# Developer tool: refresh po/macpilot.pot, merge into po/*.po and compile locale/*/LC_MESSAGES/macpilot.mo
# Needs the gettext tools (xgettext, msgmerge, msgfmt). Users don't need this.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
xgettext --language=Python --from-code=UTF-8 --keyword=_ --keyword=N_ --keyword=ngettext:1,2 \
         --add-comments=TRANSLATORS --package-name=MacPilot --package-version="$(sed -n 's/^VERSION = "\(.*\)"/\1/p' macpilot.py)" \
         --msgid-bugs-address=https://github.com/netlusche/MacPilot/issues -o po/macpilot.pot macpilot.py
for po in po/*.po; do
    lang="$(basename "$po" .po)"
    msgmerge --quiet --update --backup=none --no-fuzzy-matching "$po" po/macpilot.pot
    mkdir -p "locale/$lang/LC_MESSAGES"
    msgfmt --check --statistics -o "locale/$lang/LC_MESSAGES/macpilot.mo" "$po"
done
