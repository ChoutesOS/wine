# Credits

choutes-wine is based on the open-source `wine` project of Raye Linux:
https://github.com/Raye-Linux/wine

Original work: copyright 2026 Raye Linux (techoraye and contributors).
License: GPL-3.0-or-later for ChoutesOS's own code, LGPL-2.1-or-later for the patches (like Wine). The license texts are in `LICENSE`.
The copyright lines at the top of each source file are kept as they were.

## Changes made by ChoutesOS

Modified by ChoutesOS on 25 December 2026:

- Renamed everything to ChoutesOS: package names, paths, identifiers and texts.
- Replaced the old packaging with packaging/PKGBUILD for pacman; one choutes-wine package that also provides wine.
- The icon patch now carries the ChoutesOS logo.
- build.sh builds with makepkg; tools/our-profiles.sh decides which Windows profiles are installed.
- Tests read packaging/PKGBUILD.

Modified by ChoutesOS on 30 December 2026:

- DXVK-Sarek tier for older graphics cards (choutes-wine-gpu, choutes-wine-d3d, packaging/PKGBUILD).
- Compiler flags and thread priority limits.

## Third-party work used

- DXVK-Sarek (https://github.com/pythonlover02/DXVK-Sarek), zlib license, copyright Philip Rebohle, Joshua Ashton and the DXVK-Sarek contributors. Shipped unchanged; its license is installed as share/wine/choutes/licenses/dxvk-sarek.
- The compiler flags follow those Valve's Proton builds with.

ChoutesOS's changes are released under the same license as the original work.
