"""choutes-wine-d3d: the Direct3D DLLs in a space follow the graphics card.

DXVK and DXVK-Sarek both load from the space's system folders. When
choutes-wine-gpu says Sarek, Sarek's DLLs go there; when the card can run
DXVK again, DXVK's come back. A DLL a person put there by hand stays.
"""
import os
import pathlib
import subprocess
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE.parent / "release" / "windows" / "choutes-wine-d3d"
NAMES = ("d3d8.dll", "d3d9.dll", "d3d10core.dll", "d3d11.dll", "dxgi.dll")


class WineD3dTest(unittest.TestCase):
    def setUp(self):
        self.tmp = pathlib.Path(tempfile.mkdtemp())
        self.share = self.tmp / "share"
        for kind in ("choutes", "choutes-sarek"):
            for arch in ("x86_64-windows", "i386-windows"):
                d = self.share / kind / arch
                d.mkdir(parents=True)
                for n in NAMES:
                    (d / n).write_text(f"{kind} {arch} {n}\n")
        self.prefix = self.tmp / "prefix"
        for sub, arch in (("system32", "x86_64-windows"), ("syswow64", "i386-windows")):
            d = self.prefix / "drive_c/windows" / sub
            d.mkdir(parents=True)
            for n in NAMES:   # wine.inf put DXVK there
                (d / n).write_text((self.share / "choutes" / arch / n).read_text())
        (self.prefix / "system.reg").write_text("WINE REGISTRY Version 2\n")
        self.gpu = self.tmp / "choutes-wine-gpu"

    def run_tool(self, d3d, *args):
        self.gpu.write_text("#!/bin/sh\n[ \"$1\" = --env ] || exit 9\n"
                            f"echo \"CHOUTES_WINE_OVERRIDES=''\"\necho CHOUTES_WINE_D3D={d3d}\n"
                            f"[ {d3d} = dxvk ]\n")
        self.gpu.chmod(0o755)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.tmp), "WINEPREFIX": str(self.prefix),
               "CHOUTES_WINE_GPU": str(self.gpu), "CHOUTES_WINE_SHARE": str(self.share)}
        return subprocess.run(["sh", str(TOOL), *args], env=env, capture_output=True, text=True)

    def dll(self, sub, name="d3d11.dll"):
        return (self.prefix / "drive_c/windows" / sub / name).read_text()

    def test_sarek_goes_in_and_dxvk_comes_back(self):
        done = self.run_tool("sarek")
        self.assertEqual(done.returncode, 1)
        self.assertIn("CHOUTES_WINE_D3D=sarek", done.stdout)
        for n in NAMES:
            self.assertEqual(self.dll("system32", n), f"choutes-sarek x86_64-windows {n}\n")
            self.assertEqual(self.dll("syswow64", n), f"choutes-sarek i386-windows {n}\n")
        self.assertEqual(self.run_tool("dxvk").returncode, 0)
        self.assertEqual(self.dll("system32"), "choutes x86_64-windows d3d11.dll\n")
        self.assertEqual(self.dll("syswow64"), "choutes i386-windows d3d11.dll\n")
        self.assertFalse([p for p in self.prefix.rglob("*.choutes.*")])

    def test_a_dll_put_there_by_hand_stays(self):
        mine = self.prefix / "drive_c/windows/system32/d3d9.dll"
        mine.write_text("a d3d9 wrapper\n")
        self.run_tool("sarek")
        self.assertEqual(mine.read_text(), "a d3d9 wrapper\n")
        self.assertEqual(self.dll("system32"), "choutes-sarek x86_64-windows d3d11.dll\n")

    def test_opengl_and_a_new_space_touch_nothing(self):
        before = self.dll("system32")
        self.run_tool("opengl")
        self.assertEqual(self.dll("system32"), before)
        (self.prefix / "system.reg").unlink()
        self.run_tool("sarek")
        self.assertEqual(self.dll("system32"), before)

    def test_space_argument_reaches_the_probe(self):
        self.gpu.write_text("#!/bin/sh\necho \"$@\" > " + str(self.tmp / "args") + "\n")
        self.gpu.chmod(0o755)
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.tmp), "WINEPREFIX": str(self.prefix),
               "CHOUTES_WINE_GPU": str(self.gpu), "CHOUTES_WINE_SHARE": str(self.share)}
        subprocess.run(["sh", str(TOOL), "--space", "/games/x"], env=env, check=False)
        self.assertEqual((self.tmp / "args").read_text().strip(), "--env --space /games/x")


if __name__ == "__main__":
    unittest.main()
