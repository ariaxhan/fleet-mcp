"""Credential-free equivalence and checkpoint isolation for parallel power."""
import pathlib
import sys
import tempfile
import unittest
from statistics import stdev
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'benchmark/harness'))
import power
import parallel_power

PILOT = [-.2, -.1, -.3, -.15, -.2, -.22, -.16, -.14, -.19, -.21]


class ParallelPower(unittest.TestCase):
    def test_exact_serial_equivalence_and_resume(self):
        with tempfile.TemporaryDirectory() as directory:
            kwargs = dict(ns=[30, 31], trials=2, resamples=20,
                          planning_sd=stdev(PILOT)*2, planning_sd_source='synthetic test')
            actual, metadata = parallel_power.run(PILOT, checkpoint_dir=directory, workers=2,
                                                  progress=lambda message: None, **kwargs)
            self.assertEqual(actual, power.primary(PILOT, **kwargs))
            resumed, receipt = parallel_power.run(PILOT, checkpoint_dir=directory, workers=1,
                                                  progress=lambda message: None, **kwargs)
            self.assertEqual(resumed, actual)
            self.assertEqual(receipt['reused_n'], [30, 31])
            changed, different = parallel_power.run(PILOT, checkpoint_dir=directory, workers=1,
                                                    progress=lambda message: None,
                                                    **{**kwargs, 'seed': power.SEED+1})
            self.assertNotEqual(metadata['input_key'], different['input_key'])
            self.assertEqual(different['reused_n'], [])
            self.assertEqual(changed, power.primary(PILOT, **{**kwargs, 'seed': power.SEED+1}))

    def test_corrupt_checkpoint_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            kwargs = dict(ns=[30], trials=1, resamples=20, checkpoint_dir=directory,
                          workers=1, progress=lambda message: None)
            _, receipt = parallel_power.run(PILOT, **kwargs)
            checkpoint = pathlib.Path(directory) / receipt['input_key'] / 'n-30.json'
            checkpoint.write_text('{}')
            with self.assertRaises(ValueError):
                parallel_power.run(PILOT, **kwargs)
