# Changelog

## 2026.12.30

- Older graphics cards run Direct3D 8 to 11 on DXVK-Sarek 1.15.0 (built from source) when the newest DXVK cannot start on them; until now they fell back to OpenGL. choutes-wine-gpu picks DXVK, DXVK-Sarek or OpenGL, and the new choutes-wine-d3d puts the matching DLLs in the Windows space before a program starts. direct3d=sarek forces it.
- The probe now also requires VK_KHR_swapchain for DXVK, as DXVK does.
- Built with tuned compiler flags that still run on every 64-bit x86 processor, and the Windows DLLs keep 4 KiB file alignment.
- Wine's server may now raise and lower thread priorities (limits.d rule), so games and audio threads get the priority they ask for.

## 2026.12.25

- First ChoutesOS release of choutes-wine.
- Renamed everything to ChoutesOS: package names, paths, identifiers and texts.
- Replaced the old packaging with packaging/PKGBUILD for pacman; one choutes-wine package that also provides wine.
- The icon patch now carries the ChoutesOS logo.
- build.sh builds with makepkg; tools/our-profiles.sh decides which Windows profiles are installed.
- Tests read packaging/PKGBUILD.
