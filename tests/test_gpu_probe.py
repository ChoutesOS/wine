"""choutes-wine-gpu: Direct3D on DXVK where it can start, then DXVK-Sarek.

A Dell Latitude E5450 (Intel HD Graphics 5500, Mesa 26.0.8) reports
Vulkan 1.3 but has no descriptor indexing: DXVK 3.1.1 found no adapter
and the game did not start (Discord, 2026-12-10). The probe asks every
feature and extension DXVK 3.1 and VKD3D-Proton 3.1 refuse to start
without, and what DXVK-Sarek 1.15 needs (Vulkan 1.1 and a swapchain), through a made-up Vulkan loader (tests/samples/fake-vulkan) that
plays the GPUs in tests/samples/gpus.
"""
import os
import pathlib
import shutil
import subprocess
import tempfile
import time
import unittest

HERE = pathlib.Path(__file__).resolve().parent
TOOL = HERE.parent / "tools" / "choutes-wine-gpu.c"
FAKE = HERE / "samples" / "fake-vulkan" / "fake_vulkan.c"
GPUS = HERE / "samples" / "gpus"
BUILTIN = "CHOUTES_WINE_OVERRIDES='d3d8,d3d9,d3d10core,d3d11,dxgi,d3d12,d3d12core=b'\nCHOUTES_WINE_D3D=opengl"
SAREK = "CHOUTES_WINE_OVERRIDES='d3d12,d3d12core=b'\nCHOUTES_WINE_D3D=sarek"
VULKAN = "CHOUTES_WINE_OVERRIDES=''\nCHOUTES_WINE_D3D=dxvk"
NVAPI = "CHOUTES_WINE_OVERRIDES='nvapi,nvapi64,nvofapi64=n'\nDXVK_ENABLE_NVAPI=1\nCHOUTES_WINE_D3D=dxvk"


@unittest.skipUnless(shutil.which("cc") and pathlib.Path("/usr/include/vulkan/vulkan.h").exists(),
                     "needs a C compiler and the Vulkan headers")
class GpuProbeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dir = pathlib.Path(tempfile.mkdtemp())
        subprocess.run(["cc", "-shared", "-fPIC", "-o", str(cls.dir / "libvulkan.so.1"), str(FAKE)], check=True)
        subprocess.run(["cc", "-O2", "-Wall", "-Werror", "-o", str(cls.dir / "choutes-wine-gpu"), str(TOOL), "-ldl"],
                       check=True)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir)

    def setUp(self):
        # a computer of its own: home, cache, /sys, /proc and Vulkan drivers
        self.home = pathlib.Path(tempfile.mkdtemp(dir=self.dir))
        self.root = self.home / "root"
        card = self.root / "sys/class/drm/card0/device"
        card.mkdir(parents=True)
        (card / "vendor").write_text("0x8086\n")
        (card / "device").write_text("0x1616\n")
        icd = self.root / "usr/share/vulkan/icd.d"
        icd.mkdir(parents=True)
        (icd / "intel_hasvk_icd.x86_64.json").write_text(
            '{"ICD": {"library_path": "libvulkan_intel_hasvk.so", "api_version": "1.3.335"}}\n')
        self.driver = self.root / "usr/lib/x86_64-linux-gnu/libvulkan_intel_hasvk.so"
        self.driver.parent.mkdir(parents=True)
        self.driver.write_bytes(b"mesa 26.0.8")
        self.log = self.home / "journal.txt"

    def env(self, gpus, **more):
        env = {"PATH": "/usr/bin:/bin", "LD_LIBRARY_PATH": str(self.dir), "HOME": str(self.home),
               "CHOUTES_WINE_GPU_ROOT": str(self.root), "CHOUTES_WINE_GPU_LOG": str(self.log)}
        if gpus:
            env["FAKE_VK_SPEC"] = str(gpus if os.path.isabs(str(gpus)) else GPUS / gpus)
        env.update(more)
        return env

    def run_tool(self, gpus, *args, **more):
        return subprocess.run([str(self.dir / "choutes-wine-gpu"), *args], env=self.env(gpus, **more),
                              capture_output=True, text=True)

    def overrides(self, gpus, *args, **more):
        return self.run_tool(gpus, "--env", *args, **more).stdout.strip()

    def journal(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    # ---- the machines ------------------------------------------------

    def test_hd5500_runs_on_dxvk_sarek(self):
        done = self.run_tool("intel-hd5500.txt", "--env")
        self.assertEqual(done.returncode, 1)
        self.assertEqual(done.stdout.strip(), SAREK)
        report = self.run_tool("intel-hd5500.txt").stdout
        self.assertIn("Intel(R) HD Graphics 5500 (BDW GT2): integrated, Vulkan 1.3; DXVK: no, needs descriptorIndexing; "
                      "DXVK-Sarek: yes;", report)
        self.assertIn("Direct3D: DXVK-Sarek (Vulkan) on Intel(R) HD Graphics 5500 (BDW GT2); no Direct3D 12", report)

    def test_the_log_says_it_once_in_plain_words(self):
        for _ in range(3):
            self.run_tool("intel-hd5500.txt", "--env")
        lines = self.journal()
        self.assertEqual(len(lines), 1, lines)
        self.assertIn("Choutes WinLayer: Intel(R) HD Graphics 5500 (BDW GT2) cannot run the newest DXVK", lines[0])
        self.assertIn("(it lacks descriptorIndexing), so Direct3D 8 to 11 run on DXVK-Sarek", lines[0])
        self.assertNotIn("Wine", lines[0].replace("WinLayer", ""))

    def test_modern_amd_and_nvidia_stay_on_vulkan(self):
        done = self.run_tool("amd-rx6600.txt", "--env")
        self.assertEqual((done.returncode, done.stdout.strip()), (0, VULKAN))
        nv = self.root / "proc/driver/nvidia"
        nv.mkdir(parents=True)
        (nv / "version").write_text("NVRM version: NVIDIA UNIX x86_64 Kernel Module  580.105.08\n")
        self.assertEqual(self.overrides("nvidia-rtx3060.txt"), NVAPI)

    def test_hybrid_laptop_uses_the_gpu_dxvk_picks(self):
        nv = self.root / "proc/driver/nvidia"
        nv.mkdir(parents=True)
        (nv / "version").write_text("NVRM version: 580.105.08\n")
        self.assertEqual(self.overrides("hybrid-hd5500-gtx840m.txt"), NVAPI)
        self.assertIn("Direct3D: Vulkan on NVIDIA GeForce 840M", self.run_tool("hybrid-hd5500-gtx840m.txt").stdout)

    def test_hybrid_laptop_with_an_old_geforce_uses_the_intel_gpu(self):
        self.assertEqual(self.overrides("hybrid-uhd620-kepler.txt"), VULKAN)
        report = self.run_tool("hybrid-uhd620-kepler.txt").stdout
        self.assertIn("NVIDIA GeForce GT 740M: discrete, Vulkan 1.2; DXVK: no, needs Vulkan 1.3", report)
        self.assertIn("Direct3D: Vulkan on Intel(R) UHD Graphics 620 (KBL GT2)", report)

    def test_no_vulkan_at_all_draws_with_opengl(self):
        self.assertEqual(self.overrides(None), BUILTIN)
        self.assertEqual(self.overrides("amd-rx6600.txt", FAKE_VK_NOINSTANCE="1"), BUILTIN)
        self.assertEqual(self.overrides("llvmpipe-only.txt"), BUILTIN)
        said = self.journal()
        self.assertIn("no graphics card with Vulkan", " ".join(said))
        self.assertFalse([l for l in said if "software renderer" in l], said)

    # ---- everything DXVK 3.1 requires (the guards) -------------------

    def spec(self, line):
        path = self.home / "gpu.txt"
        path.write_text("name=Made-up_GPU type=discrete vendor=0x1002 api=1.3 " + line + "\n")
        return path

    def test_each_dxvk_requirement_counts(self):
        for line, needs in (("no=descriptorIndexing", "descriptorIndexing"),
                            ("no=dynamicRendering", "dynamicRendering"),
                            ("no=geometryShader", "geometryShader"),
                            ("no=robustBufferAccess2", "robustBufferAccess2"),
                            ("no=nullDescriptor", "nullDescriptor"),
                            ("no=maintenance6", "maintenance6"),
                            ("no=depthClipEnable", "depthClipEnable"),
                            ("noext=VK_EXT_robustness2", "robustBufferAccess2"),
                            ("noext=VK_KHR_load_store_op_none", "VK_KHR_load_store_op_none"),
                            ("noext=VK_KHR_maintenance5", "maintenance5"),
                            ("push=128", "256 bytes of push constants"),
                            ("api=1.2", "Vulkan 1.3")):
            with self.subTest(line):
                shutil.rmtree(self.home / ".cache", ignore_errors=True)
                gpu = self.spec(line)
                self.assertEqual(self.overrides(gpu), SAREK)
                self.assertIn("DXVK: no, needs " + needs + "; DXVK-Sarek: yes;", self.run_tool(gpu).stdout)

    def test_each_dxvk_sarek_requirement_counts(self):
        for line, needs in (("api=1.0", "Vulkan 1.1"),
                            ("graphics=0", "a graphics queue"),
                            ("noext=VK_KHR_swapchain", "VK_KHR_swapchain")):
            with self.subTest(line):
                shutil.rmtree(self.home / ".cache", ignore_errors=True)
                gpu = self.spec(line)
                self.assertEqual(self.overrides(gpu), BUILTIN)
                self.assertIn("DXVK-Sarek: no, needs " + needs + ";", self.run_tool(gpu).stdout)
        self.assertIn("(it lacks VK_KHR_swapchain), so Windows games draw with OpenGL", self.journal()[-1])
        shutil.rmtree(self.home / ".cache")
        self.assertEqual(self.overrides(self.spec("api=1.1")), SAREK)

    def test_dxvk_device_filter_is_followed(self):
        self.assertEqual(self.overrides("amd-rx6600.txt", DXVK_FILTER_DEVICE_NAME="GeForce"), BUILTIN)
        self.assertEqual(self.overrides("amd-rx6600.txt", DXVK_FILTER_DEVICE_NAME="RX 6600"), VULKAN)

    def test_no_direct3d_12_is_said_and_9_to_11_stay_on_vulkan(self):
        self.assertEqual(self.overrides("no-xfb-queries.txt"), VULKAN)
        self.assertIn("VKD3D-Proton: no, needs transformFeedbackQueries", self.run_tool("no-xfb-queries.txt").stdout)
        self.assertIn("DirectX 12 games cannot run on it", " ".join(self.journal()))
        for line, needs in (("no=robustImageAccess2", "robustImageAccess2"),
                            ("noext=VK_KHR_push_descriptor", "VK_KHR_push_descriptor"),
                            ("no=vertexAttributeInstanceRateZeroDivisor", "vertexAttributeInstanceRateZeroDivisor"),
                            ("texel=0", "single texel buffer alignment")):
            with self.subTest(line):
                shutil.rmtree(self.home / ".cache", ignore_errors=True)
                gpu = self.spec(line)
                self.assertEqual(self.overrides(gpu), VULKAN)
                self.assertIn("VKD3D-Proton: no, needs " + needs, self.run_tool(gpu).stdout)

    # ---- the person's choice -----------------------------------------

    def test_a_choice_wins_over_the_probe(self):
        conf = self.home / ".config/choutes"
        conf.mkdir(parents=True)
        system = self.home / "etc-windows.conf"
        space = self.home / "space"
        space.mkdir()
        # forced Vulkan on the HD 5500 (the person knows better), said once
        self.assertEqual(self.overrides("intel-hd5500.txt", CHOUTES_WINDOWS_DIRECT3D="vulkan"), VULKAN)
        self.assertIn("This graphics card may not run it, so games may not start.", self.journal()[-1])
        system.write_text("debug=off\ndirect3d = opengl\n")
        self.assertEqual(self.overrides("amd-rx6600.txt", CHOUTES_WINDOWS_CONF=str(system)), BUILTIN)
        (conf / "windows.conf").write_text("direct3d=vulkan\n")
        self.assertEqual(self.overrides("intel-hd5500.txt", CHOUTES_WINDOWS_CONF=str(system)), VULKAN)
        (space / ".choutes-windows.conf").write_text("direct3d=opengl\n")
        self.assertEqual(self.overrides("amd-rx6600.txt", "--space", str(space)), BUILTIN)
        self.assertIn("as set in the program's settings", self.journal()[-1])
        self.assertEqual(self.overrides("amd-rx6600.txt", "--space", str(space), CHOUTES_WINDOWS_DIRECT3D="vulkan"),
                         VULKAN)
        self.assertEqual(self.overrides("amd-rx6600.txt", "--space", str(space), CHOUTES_WINDOWS_DIRECT3D="sarek"),
                         SAREK)
        # auto, or a word it does not know, leaves the probe's answer
        (space / ".choutes-windows.conf").write_text("direct3d=auto\n")
        (conf / "windows.conf").write_text("direct3d=metal\n")
        self.assertEqual(self.overrides("intel-hd5500.txt", "--space", str(space)), SAREK)

    def test_proton_gets_sarek_or_wined3d_where_dxvk_cannot_run(self):
        done = self.run_tool("intel-hd5500.txt", "--proton")
        self.assertEqual((done.returncode, done.stdout.strip()), (1, "PROTON_DXVK_SAREK=1"))
        shutil.rmtree(self.home / ".cache")
        done = self.run_tool(self.spec("api=1.0"), "--proton")
        self.assertEqual((done.returncode, done.stdout.strip()), (1, "PROTON_USE_WINED3D=1"))
        shutil.rmtree(self.home / ".cache")    # another computer
        self.assertEqual(self.run_tool("amd-rx6600.txt", "--proton").stdout.strip(), "")
        self.assertEqual(self.run_tool("intel-hd5500.txt", "--proton", CHOUTES_WINDOWS_DIRECT3D="vulkan").stdout.strip(),
                         "")

    # ---- the kept answer ---------------------------------------------

    def test_the_answer_is_kept_until_the_driver_or_the_gpu_changes(self):
        self.assertEqual(self.overrides("intel-hd5500.txt"), SAREK)
        self.assertTrue((self.home / ".cache/choutes/winlayer-gpu").is_file())
        # Choutes Proton reads the first number: DXVK's answer
        self.assertEqual((self.home / ".cache/choutes/winlayer-gpu").read_text().splitlines()[1], "0 0 0 1")
        # kept: the same machine is not asked again, whatever the fake says
        self.assertEqual(self.overrides("amd-rx6600.txt"), SAREK)
        # a Mesa update replaces the driver library
        later = time.time() + 60
        os.utime(self.driver, (later, later))
        self.assertEqual(self.overrides("amd-rx6600.txt"), VULKAN)
        # a new GPU
        self.assertEqual(self.overrides("intel-hd5500.txt"), VULKAN)
        card = self.root / "sys/class/drm/card1/device"
        card.mkdir(parents=True)
        (card / "vendor").write_text("0x1002\n")
        (card / "device").write_text("0x73ff\n")
        self.assertEqual(self.overrides("intel-hd5500.txt"), SAREK)
        # NVIDIA's driver updated
        nv = self.root / "proc/driver/nvidia"
        nv.mkdir(parents=True)
        (nv / "version").write_text("NVRM version: 580.105.08\n")
        self.assertEqual(self.overrides("nvidia-rtx3060.txt"), NVAPI)

    def test_a_verdict_of_the_older_probes_is_not_read_back(self):
        runtime = pathlib.Path(tempfile.mkdtemp(dir=self.dir))
        boot = pathlib.Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        for name in ("choutes-wine-gpu", "choutes-wine-gpu.2"):
            (runtime / name).write_text(f"{boot} 1 0\n")
        self.assertEqual(self.overrides("intel-hd5500.txt", XDG_RUNTIME_DIR=str(runtime)), SAREK)


if __name__ == "__main__":
    unittest.main()
