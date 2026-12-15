"""Credential-free numerical validation, no benchmark agents."""
import math
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]/'benchmark/harness'))
import stats
import power


class Power(unittest.TestCase):
    def test_chi_square_reference(self):
        self.assertAlmostEqual(power.chi2_ppf(.05, 9), 3.325112843066815, places=10)
        self.assertAlmostEqual(power.chi2_ppf(.05, 2), -2*math.log(.95), places=12)
        self.assertGreater(power.sd_upper(list(range(10))), 3)

    def test_global_optimizer_against_exhaustive_small_law(self):
        for n in (1, 2, 5, 8):
            for delta in (-1, -.5, -.05, 0, .5, 1):
                for observed in range(-n, n+1):
                    actual = stats.paired_tail(n, observed, delta)
                    dense = 0
                    for j in range(101):
                        s = abs(delta)+(1-abs(delta))*j/100
                        p,q=(s+delta)/2,(s-delta)/2
                        value = sum(stats._trinom(n,x,y,p,q,1-p-q)
                                    for x in range(n+1) for y in range(n-x+1)
                                    if x-y>=observed)
                        dense=max(dense,value)
                    self.assertGreaterEqual(actual+1e-12,dense)
                    self.assertLess(actual-dense, .001)

    def test_confirmatory_size_global_bounds(self):
        for n in (30, 50):
            for observed in (0, 3):
                actual = stats.paired_tail(n, observed, -.05)
                dense = 0.0
                for j in range(1001):
                    s = .05 + .95*j/1000
                    dist = stats._sum_distribution(n, (s-.05)/2, (s+.05)/2)[-1]
                    dense = max(dense, sum(dist[n+observed:]))
                self.assertGreaterEqual(actual+1e-12, dense)
                self.assertLess(actual-dense, 1e-4)
        result = stats.paired_noninferiority(0, 0, 30, 0)
        self.assertFalse(result['reject'])
        self.assertFalse(result['test_reject'])

    def test_correctness_cutoff_matches_actual_bound_decision(self):
        for n in (30, 50):
            cutoff = power.rejection_cutoff(n)
            for observed, expected in ((cutoff-1, False), (cutoff, True)):
                if observed > n:
                    continue
                result = stats.paired_noninferiority(max(observed,0), max(-observed,0),
                                                    n-abs(observed), 0)
                self.assertEqual(result['reject'], expected)

    def test_bounds_boundaries_symmetry_and_inversion(self):
        self.assertEqual(stats.paired_bounds(0,0,0,0),[-1,1])
        lo,hi=stats.paired_bounds(0,0,30,0)
        self.assertAlmostEqual(lo,-hi,places=6)
        self.assertLess(lo,-.05)
        lower,upper=stats.paired_bounds(5,1,4,0)
        self.assertLessEqual(stats.paired_tail(10,4,lower),.025+1e-8)
        self.assertGreater(stats.paired_tail(10,4,lower+2e-6),.025)
        self.assertEqual(stats.paired_bounds(10,0,0,0)[1],1)
        self.assertEqual(stats.paired_bounds(0,10,0,0)[0],-1)
        self.assertAlmostEqual(lower,-stats.paired_bounds(1,5,4,0)[1])

    def test_simulation_repeatable_and_separate_joint_rule(self):
        pilot=[-.2,-.1,-.3,-.15,-.2,-.22,-.16,-.14,-.19,-.21]
        a=power.primary(pilot, [30], trials=3,resamples=40)
        self.assertEqual(a,power.primary(pilot,[30],trials=3,resamples=40))
        self.assertEqual(len(a['rows']),3)
        self.assertTrue(a['validation_only'])
        self.assertEqual(a['simulation_parameters'], dict(ns=[30], trials=3, resamples=40, pilot_n=10))
        for row in a['rows']:
            self.assertLessEqual(row['bca_joint'],row['bca_improvement'])
            self.assertLessEqual(row['bca_joint'],row['point_target'])
        c=power.correctness([30],trials=100)
        self.assertEqual(c,power.correctness([30],trials=100))
        self.assertTrue(all(s['rows'][0]['exact_power']<.8 for s in c['scenarios']))


if __name__=='__main__':
    unittest.main()
