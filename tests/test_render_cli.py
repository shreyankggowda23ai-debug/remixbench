import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from remixbench import SceneSpec, build_cues
from remixbench.cli import main
from remixbench.render import to_html, to_json, to_srt, to_vtt


class TestRender(unittest.TestCase):
    def setUp(self):
        self.spec = SceneSpec(title="T", hook="Hook here", script="alpha beta gamma delta",
                              cta="Do it")
        self.cues = build_cues(self.spec)

    def test_srt_format(self):
        srt = to_srt(self.cues)
        self.assertIn("00:00:00,000 -->", srt)
        self.assertIn("Hook here", srt)
        self.assertIn("Do it", srt)

    def test_vtt_format(self):
        vtt = to_vtt(self.cues)
        self.assertTrue(vtt.startswith("WEBVTT"))
        self.assertIn(".", vtt.splitlines()[2])  # dot-millis

    def test_json_round_trip(self):
        payload = json.loads(to_json(self.spec, self.cues))
        self.assertEqual(payload["title"], "T")
        self.assertEqual(len(payload["cues"]), len(self.cues))
        self.assertGreater(payload["duration"], 0)

    def test_html_preview(self):
        page = to_html(self.spec, self.cues)
        self.assertIn("<!doctype html>", page)
        self.assertIn("Hook here", page)
        self.assertIn("aspect-ratio:9/16", page)

    def test_html_escapes_title(self):
        spec = SceneSpec(title="<script>x</script>", hook="h")
        page = to_html(spec, build_cues(spec))
        self.assertIn("&lt;script&gt;", page)


class TestCli(unittest.TestCase):
    def run_main(self, argv):
        out = io.StringIO()
        with patch("sys.stdout", out), patch("sys.stderr", io.StringIO()):
            code = main(argv)
        return code, out.getvalue()

    def test_demo(self):
        code, out = self.run_main(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("DEMO PASS", out)

    def test_plan_srt_stdout(self):
        with tempfile.TemporaryDirectory() as td:
            spec_path = Path(td) / "spec.json"
            spec_path.write_text(json.dumps({
                "hook": "Wow", "script": "one two three four", "cta": "Go"}),
                encoding="utf-8")
            code, out = self.run_main(["plan", str(spec_path), "--format", "srt"])
            self.assertEqual(code, 0)
            self.assertIn("Wow", out)
            self.assertIn("-->", out)

    def test_plan_out_file_and_check(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            spec_path = root / "spec.json"
            out_path = root / "out.vtt"
            spec_path.write_text(json.dumps({
                "hook": "Wow", "script": "one two three four", "cta": "Go"}),
                encoding="utf-8")
            code, _ = self.run_main(
                ["plan", str(spec_path), "--format", "vtt", "--out", str(out_path), "--check"])
            self.assertEqual(code, 0)
            self.assertTrue(out_path.exists())
            self.assertIn("WEBVTT", out_path.read_text(encoding="utf-8"))

    def test_plan_bad_spec_exit_1(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.json"
            bad.write_text("{nope", encoding="utf-8")
            code, _ = self.run_main(["plan", str(bad)])
            self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
