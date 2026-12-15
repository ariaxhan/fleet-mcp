"""Independent, in-memory regressions for the public epic validation contract."""
import unittest

from runner.epic import validate


def independent_plan():
    """Return a fresh plan; no production state or existing test helpers needed."""
    children = []
    for index, name in enumerate(('alpha', 'beta'), start=1):
        children.append({
            'id': name,
            'title': f'Implement {name} formatter',
            'repo': 'fixture/project',
            'objective': f'Implement the isolated {name} formatter',
            'acceptance': [f'CHECK: python3.12 -m unittest tests.test_{name}'],
            'context': {
                'requirements': [f'Format {name} values as decimal strings'],
                'evidence': [f'Fixture specification: {name}(7) returns "7"'],
                'prior_work': ['The parent specifies two independent formatters'],
            },
            'files': [f'src/{name}.py'],
            'constraints': ['Use the standard library and edit only the owned file'],
            'steps': [f'Implement {name}(value) by returning str(value)'],
            'done': ['The specified verification command passes'],
            'resources': {
                'executor': 'One bounded implementation agent',
                'tools': ['Python 3.12'],
            },
            'depends_on': [],
            'covers': [index],
        })
    return {
        'parent': 'fixture/project#1',
        'objective': 'Deliver two independent decimal formatters',
        'acceptance': ['Alpha formats decimal values', 'Beta formats decimal values'],
        'complexity': {
            'size': {'score': 1, 'evidence': 'Two single-function slices'},
            'risk': {'score': 1, 'evidence': 'Pure formatting without external effects'},
            'files': {'score': 1, 'evidence': 'Two disjoint source files'},
            'dependencies': {'score': 0, 'evidence': 'Neither formatter calls the other'},
            'unknowns': {
                'score': 0,
                'evidence': 'Inputs, outputs and implementation are specified',
                'resolved': True,
            },
            'calculation': 3,
            'split_rationale': 'Each formatter owns one file and ships independently',
        },
        'children': children,
    }


class EpicContractTests(unittest.TestCase):
    def setUp(self):
        self.plan = independent_plan()
        # Every adversarial case starts from a demonstrably valid contract.
        self.assertEqual(validate(self.plan), ['alpha', 'beta'])

    def test_disjoint_independent_children_remain_parallel(self):
        self.assertEqual(validate(self.plan), ['alpha', 'beta'])
        self.assertEqual(self.plan['children'][0]['depends_on'], [])
        self.assertEqual(self.plan['children'][1]['depends_on'], [])

    def test_duplicate_file_ownership_rejected(self):
        self.plan['children'][1]['files'] = ['src/alpha.py']
        with self.assertRaisesRegex(ValueError, 'Duplicate file ownership'):
            validate(self.plan)

    def test_cyclic_prerequisites_rejected(self):
        first, second = self.plan['children']
        first['depends_on'] = [{'id': 'beta', 'reason': 'Requires beta output'}]
        second['depends_on'] = [{'id': 'alpha', 'reason': 'Requires alpha output'}]
        with self.assertRaisesRegex(ValueError, 'Dependency cycle'):
            validate(self.plan)

    def test_unresolved_unknowns_rejected(self):
        self.plan['complexity']['unknowns']['resolved'] = False
        with self.assertRaisesRegex(ValueError, 'Resolve unknowns'):
            validate(self.plan)

    def test_uncovered_parent_acceptance_rejected(self):
        self.plan['children'][1]['covers'] = [1]
        with self.assertRaisesRegex(ValueError, 'Every parent acceptance condition'):
            validate(self.plan)


if __name__ == '__main__':
    unittest.main()
