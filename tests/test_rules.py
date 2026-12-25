import unittest

from remixbench import SceneSpec, build_cues, total_duration, validate


class TestRules(unittest.TestCase):
    def test_hook_first_and_cta_last(self):
        spec = SceneSpec(hook="Stop scrolling", script="hello world this is a test",
                         cta="Follow for more")
        cues = build_cues(spec)
        self.assertEqual(cues[0].slot, "hook")
        self.assertEqual(cues[-1].slot, "cta")
        self.assertEqual(cues[-1].text, "Follow for more")

    def test_script_chunking(self):
        spec = SceneSpec(hook="H", script="one two three four five six seven eight",
                         words_per_cue=4)
        cues = [c for c in build_cues(spec) if c.slot == "caption"]
        self.assertEqual(len(cues), 2)
        self.assertEqual(cues[0].text, "one two three four")
        self.assertEqual(cues[1].text, "five six seven eight")

    def test_hook_fallback_consumes_first_chunk(self):
        spec = SceneSpec(script="one two three four five six", words_per_cue=4)
        cues = build_cues(spec)
        self.assertEqual(cues[0].slot, "hook")
        self.assertEqual(cues[0].text, "one two three four")
        self.assertEqual(cues[1].text, "five six")

    def test_stats_beats(self):
        spec = SceneSpec(script="x", stats=[{"label": "users", "value": "10k"}, "plain stat"])
        cues = build_cues(spec)
        stats = [c for c in cues if c.slot == "stat"]
        self.assertEqual(len(stats), 2)
        self.assertIn("10k users", stats[0].text)
        self.assertTrue(all(c.emphasis for c in stats))

    def test_timing_monotonic(self):
        spec = SceneSpec(hook="H", script="a b c d e f g h", stats=["42"], cta="Go")
        cues = build_cues(spec)
        for prev, cur in zip(cues, cues[1:]):
            self.assertGreaterEqual(cur.start, prev.end)
        self.assertAlmostEqual(total_duration(cues), cues[-1].end, places=3)

    def test_hook_fallback_to_script(self):
        spec = SceneSpec(script="first words of the script here now", hook_seconds=2.0)
        cues = build_cues(spec)
        self.assertEqual(cues[0].slot, "hook")
        self.assertTrue(cues[0].text.startswith("first words"))

    def test_empty_spec_no_cues_and_problems(self):
        spec = SceneSpec()
        cues = build_cues(spec)
        self.assertEqual(cues, [])
        self.assertTrue(validate(spec, cues))

    def test_validate_flags_long_cue(self):
        spec = SceneSpec(script="word " * 40, words_per_cue=40)
        cues = build_cues(spec)
        problems = validate(spec, cues)
        self.assertTrue(any("long" in p for p in problems))

    def test_validate_ok(self):
        spec = SceneSpec(hook="Hi", script="one two three", cta="Go")
        self.assertEqual(validate(spec, build_cues(spec)), [])


if __name__ == "__main__":
    unittest.main()
