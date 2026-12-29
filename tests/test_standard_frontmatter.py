from pathlib import Path
import sys
sys.path.insert(0,'scripts')
from skilllib import discover_skills, validate_skill, Skill
import unittest
class StandardFrontmatterTests(unittest.TestCase):
    def test_published_skills_follow_standard_and_preserve_attribution(self):
        allowed={'name','description','license','compatibility','metadata','allowed-tools'}
        for skill in discover_skills(Path(__file__).resolve().parents[1]):
            with self.subTest(skill=skill.root.name):
                self.assertLessEqual(set(skill.metadata),allowed)
                info=skill.metadata['metadata']
                self.assertEqual(info['author'],'Ali Assiri')
                self.assertTrue(all(isinstance(k,str) and isinstance(v,str) for k,v in info.items()))
                self.assertEqual(skill.metadata['license'],'Apache-2.0')
                self.assertTrue((skill.root/'NOTICE').is_file())
                self.assertEqual(validate_skill(skill)[0],[])
    def test_unknown_key_is_rejected(self):
        p=Path('sample-skill'); s=Skill(p,p/'SKILL.md',{'name':'sample-skill','description':'Example','unexpected':'yes'},'')
        self.assertTrue(any('unexpected' in e for e in validate_skill(s)[0]))
if __name__=='__main__': unittest.main()
