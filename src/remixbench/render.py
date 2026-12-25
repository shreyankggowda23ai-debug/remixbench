"""Renderers: cue plan -> SRT, VTT, JSON, or an HTML preview page.

The HTML preview mimics a 9:16 phone frame with cues appearing in their
zones, so a creator can eyeball timing in any browser without rendering
video. It is a timing preview, not a video renderer.
"""
from __future__ import annotations

import html
import json

from .rules import Cue, SceneSpec, SLOT_POSITIONS, total_duration


def _ts_srt(sec: float) -> str:
    sec = max(0.0, sec)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms == 1000:
        ms = 0
        s += 1
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _ts_vtt(sec: float) -> str:
    return _ts_srt(sec).replace(",", ".")


def to_srt(cues: list[Cue]) -> str:
    blocks = []
    for i, c in enumerate(cues, 1):
        blocks.append(f"{i}\n{_ts_srt(c.start)} --> {_ts_srt(c.end)}\n{c.text}\n")
    return "\n".join(blocks) + ("\n" if blocks else "")


def to_vtt(cues: list[Cue]) -> str:
    lines = ["WEBVTT", ""]
    for c in cues:
        lines.append(f"{_ts_vtt(c.start)} --> {_ts_vtt(c.end)}")
        lines.append(c.text)
        lines.append("")
    return "\n".join(lines)


def to_json(spec: SceneSpec, cues: list[Cue]) -> str:
    payload = {
        "title": spec.title,
        "duration": total_duration(cues),
        "slots": SLOT_POSITIONS,
        "cues": [c.to_dict() for c in cues],
    }
    return json.dumps(payload, indent=2, ensure_ascii=False) + "\n"


def to_html(spec: SceneSpec, cues: list[Cue]) -> str:
    total = total_duration(cues) or 1.0
    cue_data = json.dumps([c.to_dict() for c in cues], ensure_ascii=False)
    title = html.escape(spec.title or "RemixBench preview")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<style>
  body{{margin:0;background:#0b0e17;color:#eef2ff;font-family:system-ui,sans-serif;
       display:flex;flex-direction:column;align-items:center;gap:12px;padding:20px}}
  .phone{{width:min(360px,92vw);aspect-ratio:9/16;background:linear-gradient(160deg,#101736,#3b115f);
         border-radius:28px;position:relative;overflow:hidden;box-shadow:0 20px 60px rgba(0,0,0,.5)}}
  .cue{{position:absolute;left:8%;right:8%;text-align:center;font-weight:800;line-height:1.15;
       text-shadow:0 2px 14px rgba(0,0,0,.7);opacity:0;transition:opacity .18s}}
  .hook{{top:18%}} .caption{{top:66%}} .stat{{top:44%}} .cta{{top:82%}}
  .hook,.stat{{font-size:30px}} .caption{{font-size:24px}} .cta{{font-size:22px;color:#ffd166}}
  .bar{{width:min(360px,92vw);height:8px;background:#223;border-radius:99px;overflow:hidden}}
  .fill{{height:100%;background:#4da3ff;width:0%}}
  button{{background:#2f6fed;color:#fff;border:0;padding:10px 22px;border-radius:99px;font-size:15px;cursor:pointer}}
</style></head><body>
<h2 style="margin:4px 0">{title}</h2>
<div class="phone" id="phone"></div>
<div class="bar"><div class="fill" id="fill"></div></div>
<button id="play">▶ Play preview ({total:.1f}s)</button>
<script>
const CUES = {cue_data};
const TOTAL = {total};
const phone = document.getElementById('phone');
const fill = document.getElementById('fill');
const els = CUES.map(c => {{
  const d = document.createElement('div');
  d.className = 'cue ' + c.slot;
  d.textContent = c.text;
  phone.appendChild(d);
  return d;
}});
let raf = null, t0 = null;
function frame(now) {{
  const t = (now - t0) / 1000;
  if (t >= TOTAL) {{ raf = null; return; }}
  CUES.forEach((c, i) => {{ els[i].style.opacity = (t >= c.start && t < c.end) ? 1 : 0; }});
  fill.style.width = (100 * t / TOTAL) + '%';
  raf = requestAnimationFrame(frame);
}}
document.getElementById('play').onclick = () => {{
  if (raf) cancelAnimationFrame(raf);
  t0 = performance.now();
  raf = requestAnimationFrame(frame);
}};
</script></body></html>
"""
