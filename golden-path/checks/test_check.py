"""Does the check stop what it should? Uses the sample app and the charts in this repository."""
import unittest
from pathlib import Path

import check

PATH = check.HERE / 'development/leave-requests.yaml'
GOOD = """pack: handle-a-request
version: 1.2.0
owner: people-team
title: Leave requests
voice: Be brief.
rules: |
  # Moving leave

  Staff may move leave to next year.
  Limit: at most 5 days of leave

  # Anything else

  Ask us.
expect:
  - {rule: Moving leave, number: 5 days, answer: approved}
  - {rule: Moving leave, number: 1 week, answer: declined}
"""


class CheckTests(unittest.TestCase):
    def stops(self, text, says, **more):
        self.assertNotEqual(text, GOOD)
        self.assertIn(says, ' '.join(check.review(PATH, text, **more)[0]))

    def test_a_good_file_passes(self):
        self.assertEqual(check.review(PATH, GOOD)[0], [])

    def test_a_limit_nobody_meant_to_change_is_stopped(self):
        self.stops(GOOD.replace('at most 5 days', 'at most 10 days'), 'expected declined, and these rules say approved')

    def test_weak_files_are_stopped(self):
        for old, new, says in (('at most 5 days', 'up to 5 days', 'cannot be enforced'), ('people-team', 'your-team', 'which team'),
                               ('1.2.0', 'latest', 'exact version'), ('version: 1.2.0', 'version: 99.0.0', 'not published'),
                               ('owner:', 'buttons: true\nowner:', 'exactly these fields'), ('# Anything else', '# Moving leave', 'own heading'),
                               ('  - {rule: Moving leave, number: 5 days, answer: approved}\n  - {rule: Moving leave, number: 1 week, answer: declined}\n', '  []\n', 'No row'),
                               ('5 days, answer', 'five, answer', 'not a number'), ('rules: |', 'rules: {', 'not valid YAML')):
            with self.subTest(says):
                self.stops(GOOD.replace(old, new), says)

    def test_production_takes_only_what_development_runs(self):
        self.stops(GOOD.replace('Be brief.', 'Be kind.'), 'exactly what development', dev=GOOD)
        self.assertEqual(check.review(PATH, GOOD, dev=GOOD)[0], [])

    def test_the_effect_names_what_people_would_notice(self):
        new = GOOD.replace('at most 5 days', 'at most 10 days').replace('answer: declined', 'answer: approved')
        (_, code, a), (wrong, _, b) = check.review(PATH, GOOD), check.review(PATH, new)
        self.assertEqual(wrong, [])
        self.assertEqual(check.effect((code, a), (code, b)), ['| Moving leave | 1 week | declined | **approved** |'])

    def test_risky_objects_are_stopped(self):
        box = dict(image='quay.io/x:latest', securityContext={}, resources={})
        said = ' '.join(check.policy([dict(kind='Secret', metadata=dict(name='a')), dict(kind='Route', metadata=dict(name='b'), spec={}),
                                      dict(kind='Deployment', metadata=dict(name='c'), spec=dict(template=dict(spec=dict(containers=[box]))))]))
        for says in ('Secret a is not allowed', 'not encrypted', 'Pin it', 'more rights', 'how much CPU'):
            self.assertIn(says, said)


if __name__ == '__main__':
    unittest.main()
