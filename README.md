# RemixBench

**One sentence in. A timed vertical-video plan out.**

RemixBench turns a tiny spec — hook, script, a couple of stats, a
call-to-action — into a **timed caption plan**: who says what, from
when to when, and in which safe zone of a 9:16 frame. Export it as
SRT/VTT subtitles, JSON for a renderer (Remotion, ffmpeg,
CapCut templates…), or an HTML preview that plays the timing in a
fake phone frame right in your browser.

No timeline wrestling. No guessing where text is safe. Review the
plan, then render for real with your editor of choice.

## Quick start

```bash
pip install .
remixbench demo                                  # built-in example, prints the plan
remixbench plan examples/reel-spec.json --format srt
remixbench plan examples/reel-spec.json --format html --out preview.html   # open it, press Play
remixbench plan spec.json --format json --check  # JSON plan + validation report
```

Without installing (from a clone): `PYTHONPATH=src python -m remixbench demo`

Demo output (excerpt):

```text
cues     : 13   duration: 31.1s
  [hook   ]   0.0s-  2.5s  I typed one sentence. The reel edited itself.
  [caption]   2.9s-  5.0s  Drop in one clip and one
  ...
  [stat   ]  ...  24 cues timed automatically
  [cta    ]  ...  Try it: remixbench demo
DEMO PASS: plan is valid.
```

## The spec (JSON)

```json
{
  "title": "Ship a reel in 60 seconds",
  "hook": "I typed one sentence. The reel edited itself.",
  "script": "Drop in one clip and one sentence. ...",
  "stats": [
    { "label": "cues timed automatically", "value": "24" },
    { "label": "seconds of timeline fiddling", "value": "0" }
  ],
  "cta": "Try it: remixbench demo",
  "words_per_cue": 5
}
```

Timing knobs (all optional): `sec_per_word` (0.42), `hook_seconds`
(2.5), `stat_seconds` (2.0), `cta_seconds` (3.0), `gap` (0.35).
Cues are emitted in order: **hook → script captions (word-chunked,
karaoke timing) → one beat per stat → CTA**. All-caps words get
emphasis (renderers can bold/accent them).

## Slots & safe zones

| Slot | Zone | y (1080×1920) |
|---|---|---|
| `hook` | top-third | ~22% |
| `caption` | lower-third | ~72% |
| `stat` | center | ~50% |
| `cta` | bottom | ~86% |

Every cue carries its zone in JSON output so renderers don't have to
guess layout. Validate with `--check`: empty specs, over-long cues,
and >60s plans are flagged before you render anything.

## Python API

```python
from remixbench import SceneSpec, build_cues, validate
from remixbench.render import to_srt, to_html

spec = SceneSpec(hook="Stop scrolling", script="...your words...", cta="Follow")
cues = build_cues(spec)
assert validate(spec, cues) == []
srt = to_srt(cues)
```

## Honest limits

- RemixBench plans **text timing**, it does not render video. The
  HTML preview is a timing storyboard in a 9:16 frame — feed the
  SRT/JSON to Remotion/ffmpeg/your NLE for the real render (see
  also ReelForge for a Remotion harness that consumes shot-lists).
- Word-chunk timing assumes constant reading pace (`sec_per_word`);
  it is not speech-recognition timing. For narrated videos, align
  with real word timestamps from your STT step.
- Safe zones are sane defaults, not platform guarantees — TikTok/
  Reels UI overlays vary; adjust in your renderer.

## Layout

```
src/remixbench/
  rules.py    # scene spec -> timed cues + validation
  render.py   # SRT/VTT/JSON/HTML exporters
  cli.py      # argparse CLI
examples/     # reel-spec.json
tests/        # rules/render/CLI suites (unittest)
```

MIT licensed. Zero dependencies, no telemetry, no accounts.
