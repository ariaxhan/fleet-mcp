"""Reporting must honor the inverted conservative bound at the margin."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'benchmark/harness'))
import score


class CorrectnessReport(unittest.TestCase):
    def report(self, lower):
        scored = {'outcomes': [{'id': f'H{i}'} for i in range(1, 8)],
                  'fault_injection': {'opportunities': 0}, 'costs': []}
        conf = {'complete_pairs': 30, 'H1_tokens': {}, 'H2_wall': {},
                'H3_state_checks': {}, 'H6_recall_adoption': {'with_runs': 0},
                'H7_sleep': {'with_runs': 0},
                'H4_correctness': {'noninferiority': {
                    'n': 30, 'delta': 0.1, 'p': 0.001, 'margin': -0.05,
                    'bounds': [lower, 0.4]}}}
        score._fill_outcomes(scored, conf, [])
        return scored['outcomes'][3]

    def test_significant_p_cannot_override_margin_bound(self):
        self.assertIn('UNPROVEN', self.report(-0.05)['status'])
        self.assertIn('UNPROVEN', self.report(-0.051)['status'])
        result = self.report(-0.049)
        self.assertEqual(result['status'], 'NON-INFERIORITY SHOWN')
        self.assertEqual(result['ci95'], [-4.9, 40.0])


if __name__ == '__main__':
    unittest.main()
