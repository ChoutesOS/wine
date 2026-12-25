# SPDX-License-Identifier: LGPL-2.1-or-later
"""The layer is built with the kernel's ntsync:

    python3 -I -B -m unittest discover -s tests

configure turns ntsync on only when it finds linux/ntsync.h, and says
nothing when it does not: the build goes through, the package installs,
and every program falls back to the server's slower waits. So the header
is a build dependency, and the build stops if config.h came out without
it. With a built package in out/, the server and ntdll are checked for
the device too.
"""
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True


class NtsyncBuild(unittest.TestCase):
    def test_the_header_is_a_build_dependency(self):
        pkgbuild = (ROOT / "packaging" / "PKGBUILD").read_text()
        deps = re.search(r"^makedepends=\((.*?)^\)", pkgbuild, re.M | re.S).group(1)
        m = re.search(r"'linux-api-headers>=([0-9.]+)'", deps)
        self.assertIsNotNone(m, "linux-api-headers with ntsync.h not in makedepends")
        # linux/ntsync.h with the wait and event calls the layer uses: 6.14.
        self.assertGreaterEqual(tuple(int(x) for x in m.group(1).split(".")), (6, 14))

    def test_the_build_stops_without_ntsync(self):
        pkgbuild = (ROOT / "packaging" / "PKGBUILD").read_text()
        build = pkgbuild.split("\nbuild() {", 1)[1].split("\n}", 1)[0]
        self.assertIn("HAVE_LINUX_NTSYNC_H 1", build)
        self.assertIn("build/include/config.h", build)
        # In build(), not check(): makepkg --nocheck must not skip it.
        check = pkgbuild.split("\ncheck() {", 1)[1].split("\n}", 1)[0]
        self.assertNotIn("HAVE_LINUX_NTSYNC_H", check)

    def test_a_built_package_opens_the_device(self):
        pkgs = sorted((ROOT / "out").glob("choutes-wine-*-x86_64.pkg.tar.zst"))
        if not pkgs:
            self.skipTest("no built choutes-wine in out/")
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["tar", "--zstd", "-xf", str(pkgs[-1]), "-C", tmp], check=True)
            server = pathlib.Path(tmp, "opt/choutes-wine/bin/wineserver").read_bytes()
            ntdll = pathlib.Path(tmp, "opt/choutes-wine/lib/wine/x86_64-unix/ntdll.so").read_bytes()
        self.assertIn(b"/dev/ntsync", server)
        self.assertIn(b"inproc_wait", ntdll)


if __name__ == "__main__":
    unittest.main()
