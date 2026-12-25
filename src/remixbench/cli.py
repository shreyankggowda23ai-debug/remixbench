"""Command-line interface for RemixBench."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .render import to_html, to_json, to_srt, to_vtt
from .rules import SceneSpec, build_cues, spec_from_dict, total_duration, validate

DEMO_SPEC = {
    "title": "Ship a reel in 60 seconds",
    "hook": "I typed one sentence. The reel edited itself.",
    "script": (
        "Drop in one clip and one sentence. The captions time themselves, "
        "the hook lands in two seconds, and the stats get their own beat. "
        "No timeline wrestling, no guessing where text is safe. "
        "You review the plan, press render, and post."
    ),
    "stats": [
        {"label": "cues timed automatically", "value": "24"},
        {"label": "seconds of timeline fiddling", "value": "0"},
    ],
    "cta": "Try it: remixbench demo",
    "words_per_cue": 5,
}


def _load_spec(path: str) -> SceneSpec:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return spec_from_dict(data)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="remixbench",
        description="Turn a script + hook + stats into a timed caption plan (SRT/VTT/JSON/HTML preview).")
    parser.add_argument("--version", action="version", version=f"remixbench {__version__}")
    sub = parser.add_subparsers(dest="cmd")

    p = sub.add_parser("plan", help="build a cue plan from a spec.json")
    p.add_argument("spec_file")
    p.add_argument("--format", choices=["srt", "vtt", "json", "html"], default="srt")
    p.add_argument("--out", default=None)
    p.add_argument("--check", action="store_true", help="also validate and report problems")

    sub.add_parser("demo", help="run the built-in example spec")

    args = parser.parse_args(argv)
    if not args.cmd:
        parser.print_help()
        return 2

    if args.cmd == "demo":
        spec = spec_from_dict(DEMO_SPEC)
        cues = build_cues(spec)
        print(f"title    : {spec.title}")
        print(f"cues     : {len(cues)}   duration: {total_duration(cues):.1f}s")
        for c in cues:
            print(f"  [{c.slot:<7}] {c.start:5.1f}s-{c.end:5.1f}s  {c.text}")
        problems = validate(spec, cues)
        if problems:
            print("problems:")
            for p in problems:
                print(f"  - {p}")
            return 1
        print("DEMO PASS: plan is valid. Export with: remixbench plan spec.json --format html")
        return 0

    if args.cmd == "plan":
        try:
            spec = _load_spec(args.spec_file)
        except Exception as e:
            print(f"error: cannot load spec: {e}", file=sys.stderr)
            return 1
        cues = build_cues(spec)
        problems = validate(spec, cues)
        renderer = {"srt": lambda: to_srt(cues), "vtt": lambda: to_vtt(cues),
                    "json": lambda: to_json(spec, cues),
                    "html": lambda: to_html(spec, cues)}[args.format]
        out_text = renderer()
        if args.out:
            Path(args.out).write_text(out_text, encoding="utf-8")
            print(f"wrote {args.out} ({len(cues)} cues, {total_duration(cues):.1f}s)", file=sys.stderr)
        else:
            sys.stdout.write(out_text)
        if args.check:
            if problems:
                print("validation problems:", file=sys.stderr)
                for p in problems:
                    print(f"  - {p}", file=sys.stderr)
                return 1
            print(f"valid: {len(cues)} cues, {total_duration(cues):.1f}s", file=sys.stderr)
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
