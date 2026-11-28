# Changelog

All notable changes to MacPilot are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [1.1.0] – 2026-11-28

### Added
- **English user interface.** MacPilot now speaks English and German and follows the system language (German for German systems, English otherwise).
- **Language menu** in the main menu (System Default, Deutsch, English), takes effect after a restart.
- **Support for common distributions** on the maintenance page: package cache, second clean-up and orphaned packages for pacman (Arch/Manjaro), apt (Debian/Ubuntu/Linux Mint) and dnf (Fedora). Orphaned packages are still only listed, with an extra warning for apt.
- **Flatpak clean-up**: count and remove unused Flatpak runtimes and extensions.
- **Clearer power profile hint**: explains whether TLP or tuned is active, or which package to install.
- **Installer detects the distribution** and prints the matching package command, checks for libadwaita 1.4 or newer and points out a missing `applesmc` module. Messages in English and German, app menu entry with German name and description.
- **Model names for all Intel MacBooks up to 2015** (MacBook Pro 2008 to 2015, MacBook Air 2010 to 2015, MacBook 2010 and 2015).
- Hint on the overview when running on non-Apple hardware.
- `--diagnose` also shows language, distribution family, package manager, Flatpak and Apple hardware detection.
- Translation workflow with gettext (`po/`, `locale/`, `tools/update-translations.sh`).
- English README (`README.md`) and German README (`README.de.md`) with a supported hardware table and screenshots in both languages.

### Changed
- Focus clearly defined: **Intel MacBooks up to 2015** running Linux.
- Numbers, units (RPM / U/min) and durations follow the interface language.
- Package manager output is parsed with `LC_ALL=C`, independent of the system language.

### Fixed
- Singular forms in German and English (e.g. “1 day” / „1 Tag“, “1 orphaned package” / „1 verwaistes Paket“).

## [1.0.0] – 2026-11-27

### Added
- First release: overview with gauges and history, battery, thermals with heat warning, controls for brightness, power profiles and “stay awake”, processes, maintenance for Arch/Manjaro.
- German user interface, installer for `~/.local`.

[1.1.0]: https://github.com/netlusche/MacPilot/releases/tag/v1.1.0
[1.0.0]: https://github.com/netlusche/MacPilot/releases/tag/v1.0.0
