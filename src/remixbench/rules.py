"""Rule engine: a scene spec -> a list of caption cues.

A cue is a timed on-screen text event: when it appears, what it says,
and which visual slot it uses (hook / caption / stat / cta). The video
renderer (or an external editor like Remotion) consumes cues; this
module decides *what to say when* so creators don't hand-time 30 cues.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

WORD_RE = re.compile(r"[A-Za-z0-9']+")

# Slots mapped to typical safe areas in a 1080x1920 frame. Renderers may
# override; these are sane defaults, documented in the README.
SLOT_POSITIONS = {
    "hook": {"zone": "top-third", "y_frac": 0.22},
    "caption": {"zone": "lower-third", "y_frac": 0.72},
    "stat": {"zone": "center", "y_frac": 0.50},
    "cta": {"zone": "bottom", "y_frac": 0.86},
}


@dataclass
class Cue:
    start: float
    end: float
    text: str
    slot: str
    emphasis: bool = False

    def to_dict(self) -> dict:
        return {
            "start": round(self.start, 3),
            "end": round(self.end, 3),
            "text": self.text,
            "slot": self.slot,
            "emphasis": self.emphasis,
            "zone": SLOT_POSITIONS.get(self.slot, {}).get("zone", ""),
        }


@dataclass
class SceneSpec:
    title: str = ""
    hook: str = ""
    script: str = ""
    stats: list = field(default_factory=list)      # list of (label, value) or str
    cta: str = ""
    words_per_cue: int = 4
    sec_per_word: float = 0.42
    hook_seconds: float = 2.5
    stat_seconds: float = 2.0
    cta_seconds: float = 3.0
    gap: float = 0.35


def _words(text: str) -> list[str]:
    return WORD_RE.findall(text or "")


def build_cues(spec: SceneSpec) -> list[Cue]:
    cues: list[Cue] = []
    t = 0.0

    def add(text: str, slot: str, dur: float, emphasis: bool = False) -> None:
        nonlocal t
        text = " ".join(text.split()).strip()
        if not text:
            return
        cues.append(Cue(start=t, end=t + dur, text=text, slot=slot, emphasis=emphasis))
        t = t + dur + spec.gap

    # 1) Hook (title falls back to first words of script; those words are
    #    consumed so they don't repeat as the first caption)
    hook = (spec.hook or spec.title or "").strip()
    words = _words(spec.script)
    consumed = 0
    if hook:
        add(hook, "hook", spec.hook_seconds, emphasis=True)
    elif words:
        # Fallback hook = first chunk of the script (aligned with caption
        # chunking, so timing stays predictable).
        first = words[:max(1, spec.words_per_cue)]
        consumed = len(first)
        add(" ".join(first), "hook", spec.hook_seconds, emphasis=True)

    # 2) Script -> word-chunked caption cues (karaoke-style timing)
    words = words[consumed:]
    chunk = max(1, spec.words_per_cue)
    for i in range(0, len(words), chunk):
        part = words[i:i + chunk]
        dur = max(0.6, len(part) * spec.sec_per_word)
        emphasize = any(w.isupper() and len(w) > 2 for w in part)
        add(" ".join(part), "caption", dur, emphasis=emphasize)

    # 3) Stats (each gets its own beat)
    for entry in spec.stats:
        if isinstance(entry, dict):
            label = str(entry.get("label", "")).strip()
            value = str(entry.get("value", "")).strip()
            text = f"{value} {label}".strip() if value or label else ""
        elif isinstance(entry, (list, tuple)) and len(entry) >= 2:
            text = f"{entry[1]} {entry[0]}".strip()
        else:
            text = str(entry).strip()
        if text:
            add(text, "stat", spec.stat_seconds, emphasis=True)

    # 4) CTA
    if spec.cta.strip():
        add(spec.cta, "cta", spec.cta_seconds, emphasis=True)

    # Trim the trailing gap: last cue ends exactly at its end time.
    if cues:
        cues[-1].end = cues[-1].end
    return cues


def total_duration(cues: list[Cue]) -> float:
    if not cues:
        return 0.0
    return round(max(c.end for c in cues), 3)


def validate(spec: SceneSpec, cues: list[Cue]) -> list[str]:
    """Return human-readable problems with a spec/cue plan (empty = good)."""
    problems: list[str] = []
    if not spec.script.strip() and not spec.hook.strip() and not spec.title.strip():
        problems.append("spec is empty: add a hook, title, or script")
    if not cues:
        problems.append("no cues generated (empty script/hook/stats/cta?)")
        return problems
    for i, c in enumerate(cues):
        if c.end <= c.start:
            problems.append(f"cue {i} ({c.slot!r}) has non-positive duration")
        if len(c.text) > 90:
            problems.append(f"cue {i} ({c.slot!r}) is long ({len(c.text)} chars) - split it for readability")
    total = total_duration(cues)
    if total > 60:
        problems.append(f"total duration {total:.1f}s exceeds a snappy 60s short - trim the script")
    if not math.isfinite(total):
        problems.append("duration is not finite")
    return problems


def spec_from_dict(data: dict) -> SceneSpec:
    return SceneSpec(
        title=str(data.get("title", "")),
        hook=str(data.get("hook", "")),
        script=str(data.get("script", "")),
        stats=list(data.get("stats", []) or []),
        cta=str(data.get("cta", "")),
        words_per_cue=int(data.get("words_per_cue", 4) or 4),
        sec_per_word=float(data.get("sec_per_word", 0.42) or 0.42),
        hook_seconds=float(data.get("hook_seconds", 2.5) or 2.5),
        stat_seconds=float(data.get("stat_seconds", 2.0) or 2.0),
        cta_seconds=float(data.get("cta_seconds", 3.0) or 3.0),
        gap=float(data.get("gap", 0.35) if data.get("gap") is not None else 0.35),
    )
