# SPDX-License-Identifier: LGPL-2.1-or-later
"""The build flags and the thread priority range Choutes Wine ships with.

The flags tune the code for current processors but must keep it running
on every 64-bit x86 processor: no -march above nocona, no AVX.
The priority range is what Wine's server reads (RLIMIT_NICE) to map
Windows thread priorities onto Linux nice values.
"""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
PKGBUILD = (ROOT / "packaging" / "PKGBUILD").read_text()
LIMITS = ROOT / "release" / "limits" / "10-choutes-thread-priority.conf"


def build_body():
    return re.search(r"^build\(\) \{(.*?)^\}", PKGBUILD, re.M | re.S).group(1)


class Flags(unittest.TestCase):
    def test_every_x86_64_processor(self):
        body = build_body()
        for march in re.findall(r"-march=(\S+?)\"?\s", body):
            self.assertIn(march, ("nocona", "x86-64"))
        self.assertNotIn("-march=native", body)
        self.assertIn("-mno-avx", body)

    def test_windows_side_gets_the_flags(self):
        body = build_body()
        self.assertIn("CROSSCFLAGS", body)
        self.assertIn("--file-alignment,4096", body)


class ThreadPriority(unittest.TestCase):
    def test_range(self):
        rules = [l.split() for l in LIMITS.read_text().splitlines() if l.strip() and not l.startswith("#")]
        self.assertEqual(rules, [["*", "hard", "nice", "-15"]])

    def test_installed_and_kept(self):
        self.assertIn("release/limits/10-choutes-thread-priority.conf", PKGBUILD)
        self.assertIn("/etc/security/limits.d/10-choutes-thread-priority.conf", PKGBUILD)
        self.assertIn("backup=('etc/security/limits.d/10-choutes-thread-priority.conf')", PKGBUILD)


if __name__ == "__main__":
    unittest.main()
