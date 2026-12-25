# Changelog

## 2026.12.25

- First ChoutesOS release of choutes-wine.
- Renamed everything to ChoutesOS: package names, paths, identifiers and texts.
- Replaced the old packaging with packaging/PKGBUILD for pacman; one choutes-wine package that also provides wine.
- The icon patch now carries the ChoutesOS logo.
- build.sh builds with makepkg; tools/our-profiles.sh decides which Windows profiles are installed.
- Tests read packaging/PKGBUILD.
