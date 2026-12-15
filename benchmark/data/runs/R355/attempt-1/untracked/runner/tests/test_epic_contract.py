"""Independent, in-memory adversarial tests of the epic validator contract."""
import unittest

from runner.epic import validate


def independent_plan():
    """Build a fresh plan without importing fixtures from other test modules."""
    children = []
    for index, name in enumerate(('alpha', 'beta'), start=1):
        children.append({
            'id': name,
            'title': f'Implement {name} function',
            'repo': 'fixture/project',
            'objective': f'Add the specified pure {name} function',
            'acceptance': [f'CHECK: python3.12 -m unittest tests.test_{name}'],
            'context': {
                'requirements': [f'{name} returns its input unchanged'],
                'evidence': [f'The fixture specification defines {name} as identity'],
                'prior_work': ['The fixture has no existing implementation'],
            },
            'files': [f'{name}.py'],
            'constraints': ['Edit only the owned file; use the standard library'],
            'steps': [f'Define {name}(value) to return value'],
            'done': ['The documented acceptance command passes'],
            'resources': {
                'executor': 'One bounded implementation agent',
                'tools': ['Python 3.12'],
            },
            'depends_on': [],
            'covers': [index],
        })
    return {
        'parent': 'fixture/project#1',
        'objective': 'Deliver two independent identity functions',
        'acceptance': ['Alpha preserves its input', 'Beta preserves its input'],
        'complexity': {
            'size': {'score': 1, 'evidence': 'Two single-function slices'},
            'risk': {'score': 0, 'evidence': 'Pure functions without side effects'},
            'files': {'score': 1, 'evidence': 'Two disjoint implementation files'},
            'dependencies': {'score': 0, 'evidence': 'Neither function calls the other'},
            'unknowns': {
                'score': 0,
                'evidence': 'Both signatures and return values are specified',
                'resolved': True,
            },
            'calculation': 2,
            'split_rationale': 'Each pure function can ship in its own file independently',
        },
        'children': children,
    }


class EpicContractTests(unittest.TestCase):
    def setUp(self):
        self.plan = independent_plan()
        self.assertEqual(validate(self.plan), ['alpha', 'beta'])

    def test_disjoint_independent_children_keep_empty_dependencies(self):
        self.assertEqual(validate(self.plan), ['alpha', 'beta'])
        self.assertEqual(
            [child['depends_on'] for child in self.plan['children']], [[], []]
        )

    def test_duplicate_file_ownership_rejected(self):
        self.plan['children'][1]['files'] = ['alpha.py']
        with self.assertRaisesRegex(ValueError, 'Duplicate file ownership'):
            validate(self.plan)

    def test_cyclic_prerequisites_rejected(self):
        self.plan['children'][0]['depends_on'] = [
            {'id': 'beta', 'reason': 'Requires the beta API before implementation'}
        ]
        self.plan['children'][1]['depends_on'] = [
            {'id': 'alpha', 'reason': 'Requires the alpha API before implementation'}
        ]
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
