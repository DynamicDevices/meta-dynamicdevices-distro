"""Use BitBake to check the shared development-image USB/IP package selection.

Run with the build's bitbake/lib on PYTHONPATH; no image build is performed.
"""

from pathlib import Path
import re
import unittest

import bb
import bb.data
import bb.parse


ROOT = Path(__file__).resolve().parents[1]
IMAGE = ROOT / "recipes-samples/images/lmp-factory-image.bb"
DEV_INCLUDE = ROOT / "recipes-samples/images/lmp-feature-dev.inc"


class UsbipDevelopmentToolsTests(unittest.TestCase):
    def packages(self, machine, mode, extra_features=""):
        source = IMAGE.read_text()
        features = next(re.fullmatch(r'IMAGE_FEATURES \+= "(.*)"', line)[1]
                        for line in source.splitlines()
                        if line.startswith("IMAGE_FEATURES +=") and "DEV_MODE" in line)
        requirement = next(line.removeprefix("require ")
                           for line in source.splitlines()
                           if line.startswith("require ") and "lmp-feature-dev.inc" in line)
        data = bb.data.init()
        data.setVar("TOPDIR", str(ROOT))
        data.setVar("BBPATH", str(ROOT))
        data.setVar("MACHINE", machine)
        data.setVar("OVERRIDES", machine)
        data.setVar("DISTRO_FEATURES", "alsa")
        data.setVar("DEV_MODE", mode)
        data.setVar("IMAGE_FEATURES", extra_features + " " + features)
        selected = data.expand(requirement)
        if selected:
            data = bb.parse.handle(str(ROOT / selected), data, include=True)
        return (data.getVar("CORE_IMAGE_BASE_INSTALL") or "").split()

    def test_all_development_machines_get_tools(self):
        for machine in ("imx8mm-jaguar-screen", "imx8mm-jaguar-inst", "imx93-jaguar-eink"):
            with self.subTest(machine=machine):
                self.assertIn("usbip-tools", self.packages(machine, "1"))

    def test_production_does_not_get_tools(self):
        for machine in ("imx8mm-jaguar-screen", "imx8mm-jaguar-inst", "imx93-jaguar-eink"):
            for mode in ("", "0"):
                with self.subTest(machine=machine, mode=mode):
                    self.assertNotIn("usbip-tools", self.packages(machine, mode))

    def test_explicit_debug_image_uses_existing_dev_package_policy(self):
        self.assertIn("usbip-tools", self.packages("imx8mm-jaguar-screen", "0", "debug-tweaks"))

    def test_tools_are_not_in_a_machine_specific_block(self):
        generic, _ = DEV_INCLUDE.read_text().split("CORE_IMAGE_BASE_INSTALL:append:", 1)
        self.assertIn("usbip-tools", generic)


if __name__ == "__main__":
    unittest.main()
