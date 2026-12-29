import ast, importlib.util, pathlib, unittest, sys, tempfile
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
P=ROOT/'skills'/'arabic-video-overlay'/'scripts'/'apply_overlay.py'
spec=importlib.util.spec_from_file_location('overlay',P); overlay=importlib.util.module_from_spec(spec);spec.loader.exec_module(overlay)
class PublicSafety(unittest.TestCase):
 def test_each_skill_has_license_notice(self):
  for d in (ROOT/'skills').iterdir():
   if not (d/'SKILL.md').exists():continue
   self.assertEqual((d/'LICENSE').read_bytes(),(ROOT/'LICENSE').read_bytes());self.assertIn('Ali Assiri',(d/'NOTICE').read_text(encoding='utf8'))
 def test_video_not_shell_and_no_overwrite_flags(self):
  tree=ast.parse(P.read_text(encoding='utf8'))
  for n in ast.walk(tree):
   if isinstance(n,ast.Call):self.assertFalse(any(k.arg=='shell' and isinstance(k.value,ast.Constant) and k.value.value is True for k in n.keywords))
  self.assertNotIn('"-y"',P.read_text(encoding='utf8'))
 def test_probe_argv_literal(self):
  with patch.object(overlay.subprocess,'check_output',return_value='640x480') as run:
   self.assertEqual(tuple(overlay.get_video_dimensions('x & example.mp4')),(640,480));self.assertEqual(run.call_args.args[0][-1],'x & example.mp4')
 def test_existing_output_preserved(self):
  with tempfile.TemporaryDirectory() as t:
   p=pathlib.Path(t)/'file.mp4';p.write_bytes(b'preserve')
   with patch.object(sys,'argv',['overlay','--video',str(p),'--output',str(p)]),self.assertRaises(SystemExit):overlay.main()
   self.assertEqual(p.read_bytes(),b'preserve')
 def test_offline_html_and_text_escaping(self):
  s=P.read_text(encoding='utf8');self.assertIn('offline=True',s);self.assertIn('java_script_enabled=False',s);self.assertIn('html.escape(args.line1)',s);self.assertNotIn('fonts.googleapis.com',s)
if __name__=='__main__':unittest.main()
