# SPDX-License-Identifier: MIT
"""Regression tests for the displayed-percentage charge thresholds."""
from pathlib import Path
import runpy
import unittest

GUARD = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'rootfs/overlay/usr/local/sbin/light-charge-guard'))

class ChargeGuardPolicy(unittest.TestCase):
    def test_displayed_charge_cycle(self):
        charging = False
        for capacity, expected in [(30, False), (29, True), (30, True),
                                   (60, True), (79, True), (80, False),
                                   (79, False), (30, False), (29, True),
                                   (100, False)]:
            with self.subTest(capacity=capacity, previous=charging):
                charging = GUARD['decide'](capacity, charging, 30, 80)
                self.assertEqual(charging, expected)

    def test_missing_state_and_invalid_capacity(self):
        self.assertFalse(GUARD['decide'](50, None, 30, 80))
        for capacity in (-1, 101):
            with self.assertRaises(ValueError):
                GUARD['decide'](capacity, True, 30, 80)

if __name__ == '__main__':
    unittest.main()
