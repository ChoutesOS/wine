# choutes-wine

The layer that runs Windows programs on ChoutesOS: a Wine release with
ChoutesOS's patches, built as the `choutes-wine` package and installed in
`/opt/choutes-wine`, out of the way of any other copy on the system.

- `UPSTREAM` the release it is built from
- `patches/` ChoutesOS's patches, applied in order
- `capture/`, `audio/` screen capture and audio helpers
- `release/` what the package installs next to it
- `docs/` which games and programs work, and how that was checked
- `packaging/` the PKGBUILD that builds the package
- `tests/` the tests

The French texts come from the release's own catalog: `tools/po-rename.py
tools/names-fr.tsv po/fr.po` applies ChoutesOS's names to it when the release
moves.

## Build

    ./build.sh --check    # every patch applies to the release
    ./build.sh            # the package lands in out/

## Test

    python3 -m pytest tests

## License

ChoutesOS's own code is GPL-3.0-or-later; the patches are LGPL-2.1-or-later,
like Wine. See `LICENSE` and `CREDITS.md`.

## Links

- Website: https://choutes.com
