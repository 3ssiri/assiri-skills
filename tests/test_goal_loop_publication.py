from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / 'skills' / 'goal-loop'
class GoalLoopPublicationTests(unittest.TestCase):
    def test_portable_goal_contract_and_recovery_rules(self):
        skill = (ROOT / 'SKILL.md').read_text(encoding='utf-8')
        for term in ('RECONCILE_REQUIRED', 'UNKNOWN', 'CONFIRMED', 'receiver', 'UNPROVEN', 'CANCEL_REQUESTED', 'read-only', 'PAUSED_RESOURCE'):
            self.assertIn(term, skill)
        for filename in ('contract.md','adapters.md','verification.md'):
            self.assertTrue((ROOT/'references'/filename).is_file())
    def test_no_private_project_profiles_or_machine_paths(self):
        self.assertFalse((ROOT/'references'/'projects').exists())
        self.assertFalse((ROOT/'references'/'project-profiles.json').exists())
        for p in ROOT.rglob('*'):
            if p.is_file() and '__pycache__' not in p.parts:
                t=p.read_text(encoding='utf-8')
                for term in ('C:/Users/example-private', '/private/workspace', 'private@example.invalid', 'private.example.invalid', 'secret_test_prefix_'):
                    self.assertNotIn(term,t, str(p))
if __name__=='__main__': unittest.main()
