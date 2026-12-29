<p align="center">
  <img src="https://raw.githubusercontent.com/ChoutesOS/.profile/main/assets/banner.png" alt="ChoutesOS" width="100%">
</p>

<p align="center">
  <a href="https://choutes.com">Website</a> &nbsp;&middot;&nbsp;
  <a href="https://choutes.com/download.html">Download</a> &nbsp;&middot;&nbsp;
  <a href="https://help.choutes.com">Help Center</a> &nbsp;&middot;&nbsp;
  <a href="https://blog.choutes.com">News</a> &nbsp;&middot;&nbsp;
  <a href="https://discord.gg/nYdsKv7Fra">Discord</a> &nbsp;&middot;&nbsp;
  <a href="https://www.youtube.com/@ChoutesOS">YouTube</a> &nbsp;&middot;&nbsp;
  <a href="https://www.facebook.com/ChoutesOS">Facebook</a> &nbsp;&middot;&nbsp;
  <a href="https://www.tiktok.com/@choutesproject">TikTok</a> &nbsp;&middot;&nbsp;
  <a href="https://choutes.com/donate.html">Donate</a>
</p>

# Choutes Wine

The layer that runs Windows programs on ChoutesOS, behind Windows App Support. It is a Wine release with ChoutesOS's own patches, built as the `choutes-wine` package and installed in `/opt/choutes-wine`, apart from any other copy on the system.

| Path | Contents |
| --- | --- |
| `UPSTREAM` | The Wine release it is built from |
| `patches/` | ChoutesOS's patches, applied in order |
| `capture/`, `audio/` | Screen capture and audio helpers |
| `release/` | What the package installs next to Wine |
| `docs/` | Which games and programs work, and how that was checked |
| `packaging/` | The package (PKGBUILD) |
| `tests/` | The tests |

The French texts come from the release's own catalogue: `tools/po-rename.py tools/names-fr.tsv po/fr.po` applies ChoutesOS's names to it when the release moves.

## Build

```
./build.sh --check    # every patch applies to the release
./build.sh            # the package lands in out/
```

## Test

```
python3 -m pytest tests
```

## Help and bug reports

Ask on the [ChoutesOS Discord server](https://discord.gg/nYdsKv7Fra) or open an issue in this repository. To report a security problem, follow the [security policy](https://github.com/ChoutesOS/.profile/blob/main/SECURITY.md). You can also write to me at [admin@choutes.com](mailto:admin@choutes.com).

## License

ChoutesOS's own code is GPL-3.0-or-later; the patches are LGPL-2.1-or-later, like Wine. See [LICENSE](LICENSE). Credits for the original work are in [CREDITS.md](CREDITS.md).

---

<sub>ChoutesOS is developed by Wafiq (Choutes Project) in Malaysia. The ChoutesOS name, logo and artwork are not covered by the license of this repository.</sub>
