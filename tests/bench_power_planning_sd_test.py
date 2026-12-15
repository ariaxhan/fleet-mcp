"""Explicit conservative planning variance uses real pilot observations."""
import json
import math
import pathlib
import subprocess
import sys
import tempfile
import unittest
from statistics import stdev

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmark/harness'))
import power

PILOT = [-.2, -.1, -.3, -.15, -.2, -.22, -.16, -.14, -.19, -.21]


class PlanningSD(unittest.TestCase):
    def plan(self, **kwargs):
        return power.primary(PILOT, [30], trials=1, resamples=20, **kwargs)

    def test_explicit_sd_preserves_observed_values_and_original_df(self):
        selected = stdev(PILOT) * 2
        result = self.plan(planning_sd=selected, planning_sd_source='amendment maximum')
        self.assertEqual(result['pilot_sd'], stdev(PILOT))
        self.assertEqual(result['planning_sd'], selected)
        self.assertEqual(result['planning_sd_source'], 'amendment maximum')
        self.assertAlmostEqual(result['sd_upper95'], selected * math.sqrt(9 / power.chi2_ppf(.05, 9)))
        self.assertEqual(result['pilot_n'], 10)

    def test_equal_sd_preserves_simulation_and_n(self):
        default = self.plan()
        explicit = self.plan(planning_sd=stdev(PILOT), planning_sd_source='observed')
        for field in ('rows', 'selected_n', 'required_n', 'sd_upper95'):
            self.assertEqual(default[field], explicit[field])

    def test_rejects_nonconservative_or_untraceable_sd(self):
        for selected in (0, -1, stdev(PILOT) / 2, math.inf, math.nan):
            with self.subTest(selected=selected), self.assertRaises(ValueError):
                self.plan(planning_sd=selected, planning_sd_source='source')
        for source in (None, '', '   '):
            with self.subTest(source=source), self.assertRaises(ValueError):
                self.plan(planning_sd=1, planning_sd_source=source)
        with self.assertRaises(ValueError):
            self.plan(planning_sd_source='orphan source')

    def test_cli_explicit_sd(self):
        with tempfile.TemporaryDirectory() as directory:
            pilot = pathlib.Path(directory) / 'pilot.json'
            pilot.write_text(json.dumps(PILOT))
            result = subprocess.run([sys.executable, str(ROOT / 'benchmark/harness/power.py'),
                                     'primary', '--pilot', str(pilot), '--ns', '30',
                                     '--trials', '1', '--resamples', '20', '--planning-sd', '1',
                                     '--planning-sd-source', 'amendment maximum'],
                                    capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['planning_sd'], 1)
