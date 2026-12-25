# SPDX-License-Identifier: LGPL-2.1-or-later
"""The build tree gets everything the packaging reaches for:

    python3 -I -B -m unittest discover -s tests

build.sh does not build in this repository. It unpacks the upstream
tarball into work/, applies the patches, and copies a NAMED LIST of this
repository's folders in:

    cp -a "$here/tools" "$here/capture" "$here/release" "$tree/"

Then packaging/PKGBUILD builds in there. So a folder the PKGBUILD installs from
but build.sh never copies is a build that gets forty minutes in and dies
on a missing path -- or worse, installs nothing and ships a package with
the files quietly absent. Adding a folder to the tree and forgetting that
line is a one-word mistake with a three-quarter-hour feedback loop, and
nothing in the repository noticed before this test.
"""
import pathlib
import re
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True

# Folders the build does not need in the tree, and why.
NOT_NEEDED = {
    "patches": "applied to the tree, never copied into it",
    "tests": "run by build.sh before it builds anything",
    "audio": "a test program, built by hand",
    "out": "where the package lands",
    "work": "where the tree is made",
    "build": "the PKGBUILD makes it inside the tree; it is not a source",
    "packaging": "the PKGBUILD itself, read from the repository",
    ".github": "CI, not a build input",
    ".git": "not a build input",
    "docs": "read by people, not by the build",
}


def source_dirs():
    """The repository's own top-level folders, ignoring what it builds."""
    ignored = {l.strip().rstrip("/") for l in
               (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
               if l.strip() and not l.startswith("#")}
    return {p.name for p in ROOT.iterdir()
            if p.is_dir() and not p.name.startswith("__")
            and p.name not in ignored}


def copied():
    """The folders build.sh puts in the tree, from the cp line itself."""
    text = (ROOT / "build.sh").read_text(encoding="utf-8")
    line = [l for l in text.splitlines() if re.match(r'^cp -a "\$here/', l)]
    assert len(line) == 1, "build.sh no longer has exactly one cp -a line: %r" % line
    found = set(re.findall(r'"\$here/([A-Za-z0-9_.-]+)"', line[0]))
    # third-party is not copied whole: sources.txt and the cache go in by
    # name, which is what the rest of the script does just below.
    if '"$here/third-party/sources.txt"' in text:
        found.add("third-party")
    return found


def referenced_by_rules():
    """Top-level folders the PKGBUILD reads from the tree.

    Only real path references count. A bare word is not one: "--buildtype
    release" is not the release folder, and counting it would make this
    test pass for a reason that has nothing to do with what it checks.
    """
    text = (ROOT / "packaging" / "PKGBUILD").read_text(encoding="utf-8")
    # what package() takes from the repository itself is not tree input
    text = re.sub(r'"\$\(_tree\)/[^"]*"', "", text)
    dirs = source_dirs()
    found = set()
    for head in re.findall(r"(?<![A-Za-z0-9_./-])([A-Za-z0-9_-]+)/[A-Za-z0-9_.$(){}*/-]", text):
        if head in dirs and head != "packaging":
            found.add(head)
    for head in re.findall(r"-C\s+([A-Za-z0-9_-]+)", text):
        if head in dirs and head != "packaging":
            found.add(head)
    return found


class TheTreeHasWhatTheRulesNeed(unittest.TestCase):
    def test_every_folder_the_pkgbuild_uses_is_copied_into_the_tree(self):
        missing = sorted(referenced_by_rules() - copied())
        self.assertEqual(missing, [], "packaging/PKGBUILD installs from %s, but "
                                      "build.sh's cp -a line does not copy "
                                      "it into the build tree" % missing)

    def test_nothing_is_copied_that_does_not_exist(self):
        for name in sorted(copied()):
            self.assertIn(name, source_dirs(), "build.sh copies %r, which is "
                                               "not in the repository" % name)

    def test_every_folder_is_either_copied_or_knowingly_left_out(self):
        unexplained = sorted(source_dirs() - copied() - set(NOT_NEEDED))
        self.assertEqual(unexplained, [], "these folders are neither copied "
                                          "into the build tree nor listed as "
                                          "not needed: %s" % unexplained)

    def test_the_release_tree_is_shipped_by_the_rules(self):
        # release/windows carries the titles, the profiles and the reader.
        # A build that copies them in and then never installs them is the
        # same silence from the other end.
        rules = (ROOT / "packaging" / "PKGBUILD").read_text(encoding="utf-8")
        absent = [path for path in ("release/windows/titles",
                                    "tools/our-profiles.sh",
                                    "release/windows/choutes-windows-titles")
                  if path not in rules]
        self.assertEqual(absent, [], "packaging/PKGBUILD never installs %s, so the "
                                     "package would ship without it" % absent)


class TheColliderIsNotInstalled(unittest.TestCase):
    """A profile choutes-base owns the name of must not be installed here.

    pacman refuses to install two packages over one path, so installing
    release/windows/profiles/obs.profile to
    /usr/share/choutes/windows-profiles/obs.profile -- which choutes-windows-apps
    owns -- would not be a cosmetic overlap. It would make choutes-wine and
    choutes-windows-apps unable to be installed together, and the error would
    arrive at update time, to a user.
    """

    def profiles(self, *args):
        import subprocess
        r = subprocess.run(["sh", str(ROOT / "tools" / "our-profiles.sh"), *args],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()

    def test_replaces_and_the_install_list_are_two_views_of_one_decision(self):
        replaced = set(self.profiles("--replaced"))
        ours = {pathlib.Path(p).name for p in self.profiles()}
        on_disk = {p.name for p in (ROOT / "release" / "windows" / "profiles").glob("*.profile")}
        self.assertEqual(replaced | ours, on_disk,
                         "every profile is either installed by this package or "
                         "declared in REPLACES; %s is neither" %
                         sorted(on_disk - replaced - ours))
        self.assertEqual(replaced & ours, set(),
                         "%s is both declared a replacement and installed here: "
                         "that is the file conflict" % sorted(replaced & ours))

    def test_the_package_installs_only_that_list(self):
        rules = (ROOT / "packaging" / "PKGBUILD").read_text(encoding="utf-8")
        self.assertIn("$(sh tools/our-profiles.sh)", rules)
        self.assertNotIn("release/windows/profiles/*.profile", rules)


if __name__ == "__main__":
    unittest.main()
