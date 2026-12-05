"""Writes diff.md and diff.html: each clip whose transcript changed between results/wav and results/m4a."""

import difflib
import html
import json
import re
import sys
from pathlib import Path

here = Path(__file__).parent
wav = json.loads((here / "results/wav/texts.json").read_text())
m4a = json.loads((here / "results/m4a/texts.json").read_text())

NAMES = {"MTD": "MOSS-Transcribe-Diarize", "qwen3-1.7B-8bit+dflash": "Qwen3-ASR 1.7B + DFlash"}
CJK = "一-鿿"
WORD = re.compile(rf"\s*([{CJK}]|[A-Za-z0-9'.:]+|[^\sA-Za-z0-9{CJK}])")


def scores(path):
    """The per-clip error rates in mtd.md, by model then clip."""
    out, model = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            model = line[3:].strip()
            continue
        m = re.match(r"\| (\S+) \| ([0-9.]+)% \|", line)
        if m and model:
            out.setdefault(model, {}).setdefault(m[1], float(m[2]))
    return out


def tokens(s):
    """Tokens with the space before each: Chinese characters one by one, other words whole."""
    return [(m.group(0)[: len(m.group(0)) - len(m[1])], m[1]) for m in WORD.finditer(s)]


def norm(s):
    return re.sub(rf"[^\w{CJK}]", "", s.lower())


def opcodes(a, b):
    ta, tb = tokens(a), tokens(b)
    sm = difflib.SequenceMatcher(None, [t for _, t in ta], [t for _, t in tb], autojunk=False)
    return ta, tb, sm.get_opcodes()


def spaced(toks):
    return "".join(ws + t for ws, t in toks).strip()


def changes(a, b):
    """Each changed span as (WAV text, M4A text, minor): minor when only punctuation or case differ."""
    ta, tb, ops = opcodes(a, b)
    out = []
    for op, i1, i2, j1, j2 in ops:
        if op != "equal":
            x, y = spaced(ta[i1:i2]), spaced(tb[j1:j2])
            out.append((x, y, norm(x) == norm(y)))
    return out


def marked(a, b, side):
    """One side's transcript as HTML, its changed spans marked."""
    ta, tb, ops = opcodes(a, b)
    toks, cls = (ta if side == "wav" else tb), "diff"
    parts = []
    for op, i1, i2, j1, j2 in ops:
        lo, hi = (i1, i2) if side == "wav" else (j1, j2)
        seg = toks[lo:hi]
        if not seg:
            if op != "equal":
                parts.append(f'<span class="gap" title="{"M4A has text here" if side == "wav" else "WAV has text here"}"></span>')
            continue
        text = html.escape("".join(ws + t for ws, t in seg))
        if op == "equal":
            parts.append(text)
        else:
            lead = len(seg[0][0])
            parts.append(text[:lead] + f'<mark class="{cls}">' + text[lead:] + "</mark>")
    return "".join(parts).strip()


def clips():
    """Every model's changed clips, with their scores."""
    sw, sm = scores(here / "results/wav/mtd.md"), scores(here / "results/m4a/mtd.md")
    out = {}
    for model in sorted(wav["texts"], key=lambda m: m == "MTD"):  # Qwen3-ASR first, then MOSS
        rows = []
        for clip, runs in wav["texts"][model].items():
            a, b = runs[0], m4a["texts"][model][clip][0]
            notes = []
            if len(set(runs)) > 1:
                notes.append("WAV rounds differ")
            if len(set(m4a["texts"][model][clip])) > 1:
                notes.append("M4A rounds differ")
            if a == b and not notes:
                continue
            ew, em = sw[model][clip], sm[model][clip]
            verdict = "worse" if em > ew else "better" if em < ew else "same"
            rows.append(dict(clip=clip, ref=wav["refs"][clip], wav=a, m4a=b, ew=ew, em=em, verdict=verdict, notes=notes))
        out[model] = dict(rows=rows, total=len(wav["texts"][model]))
    return out


def overall(path):
    out, model = {}, None
    for line in path.read_text().splitlines():
        if line.startswith("## "):
            model = line[3:].strip()
        m = re.match(r"\| all \| \d+ \| \d+ \| ([0-9.]+)% \|", line)
        if m and model and model not in out:
            out[model] = m[1]
    return out


def markdown(data):
    lines = ["# Transcripts that changed after the M4A round trip", "",
             "Each clip: the reference, the WAV's transcript and the M4A's, and the spans that differ. Rounds of one input gave the same text unless noted.",
             "[diff.html](diff.html) shows the same with colors."]
    for model, d in data.items():
        lines += ["", f"## {NAMES.get(model, model)}", ""]
        for r in d["rows"]:
            spans = "; ".join(f"`{x or '∅'}` → `{y or '∅'}`" for x, y, _ in changes(r["wav"], r["m4a"]))
            note = f" ({', '.join(r['notes'])})" if r["notes"] else ""
            lines += [f"### {r['clip']}{note}: {r['ew']}% → {r['em']}%", "", f"- Reference: {r['ref']}",
                      f"- WAV: {r['wav']}", f"- M4A: {r['m4a']}", f"- Changed: {spans}", ""]
        lines.append(f"{d['total'] - len(d['rows'])} clips identical, {len(d['rows'])} changed.")
    return "\n".join(lines) + "\n"


STYLE = """
:root {
  /* Layout: one reading column; per model a summary strip, then a card per changed clip. */
  --bg: #f6f7f9; --surface: #ffffff; --ink: #1b1f24; --muted: #5d6673; --line: #dde1e7;
  --accent: #1f5fa8;
  --hl-bg: #fff0b8; --hl-ink: #4a3a00;
  --worse: #b42318; --better: #127a45; --same: #6b7280;
  --sans: "IBM Plex Sans", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", system-ui, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --bg: #12151a; --surface: #1a1e25; --ink: #e6e9ee; --muted: #9aa3b0; --line: #2c323c;
    --accent: #79aef0;
    --hl-bg: #4d3f0f; --hl-ink: #ffe9a3;
    --worse: #ff8a7a; --better: #6fd6a0; --same: #9aa3b0;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #12151a; --surface: #1a1e25; --ink: #e6e9ee; --muted: #9aa3b0; --line: #2c323c;
  --accent: #79aef0;
  --hl-bg: #4d3f0f; --hl-ink: #ffe9a3;
  --worse: #ff8a7a; --better: #6fd6a0; --same: #9aa3b0;
}
body { background: var(--bg); color: var(--ink); font: 15px/1.6 var(--sans);
  padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); }
.page { max-width: 980px; margin: 0 auto; padding-block: 32px 64px; display: grid; gap: 28px; }
h1 { font-size: 26px; line-height: 1.25; margin: 0; text-wrap: balance; }
h2 { font-size: 19px; margin: 0; }
p { margin: 0; max-width: 68ch; color: var(--muted); }
.legend { display: flex; flex-wrap: wrap; gap: 8px 18px; font-size: 13px; color: var(--muted); align-items: center; }
.num { font-family: var(--mono); font-variant-numeric: tabular-nums; }
table.sum { border-collapse: collapse; width: 100%; font-size: 14px; background: var(--surface); border: 1px solid var(--line); border-radius: 8px; overflow: hidden; }
table.sum th, table.sum td { text-align: left; padding: 9px 12px; border-bottom: 1px solid var(--line); }
table.sum th { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); font-weight: 600; }
table.sum tr:last-child td { border-bottom: 0; }
.wrap { overflow-x: auto; }
.controls { display: flex; flex-wrap: wrap; gap: 10px 20px; align-items: center; font-size: 14px; }
input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
section.model { display: grid; gap: 14px; }
.model-head { display: flex; flex-wrap: wrap; align-items: baseline; gap: 6px 14px; }
.model-head .num { color: var(--muted); font-size: 14px; }
article { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 14px 16px; display: grid; gap: 10px; }
.head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; }
.clip { font-family: var(--mono); font-weight: 600; }
.badge { font-size: 12px; font-weight: 600; text-transform: uppercase; letter-spacing: .05em; padding: 1px 8px; border-radius: 99px; border: 1px solid currentColor; }
.badge.worse { color: var(--worse); } .badge.better { color: var(--better); } .badge.same { color: var(--same); }
.score { font-size: 13px; color: var(--muted); }
.note { font-size: 12px; color: var(--worse); }
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip { font-size: 13px; border: 1px solid var(--line); border-radius: 6px; padding: 2px 8px; display: inline-flex; gap: 6px; align-items: center; }
.chip.minor { opacity: .6; }
.chip .a, .chip .b { background: var(--hl-bg); color: var(--hl-ink); padding: 0 4px; border-radius: 3px; }
.chip .side { font-size: 11px; color: var(--muted); letter-spacing: .04em; }
.chip .empty { color: var(--muted); font-style: italic; background: none; }
dl { margin: 0; display: grid; grid-template-columns: 5.5em 1fr; gap: 6px 12px; }
dt { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); padding-top: 3px; }
dd { margin: 0; overflow-wrap: anywhere; }
dd.ref { color: var(--muted); }
mark { border-radius: 3px; padding: 0 2px; }
mark.diff { background: var(--hl-bg); color: var(--hl-ink); }
.gap { display: inline-block; width: 3px; height: 1.1em; vertical-align: -0.2em; background: var(--muted); opacity: .5; margin: 0 2px; border-radius: 1px; }
.empty-state { color: var(--muted); font-size: 14px; }
@media (max-width: 520px) { dl { grid-template-columns: 1fr; } dt { padding-top: 0; } }
"""

SCRIPT = """
const models = document.querySelectorAll('section.model');
const scoredOnly = document.getElementById('scored-only');
function apply() {
  models.forEach(s => {
    let shown = 0;
    s.querySelectorAll('article').forEach(a => {
      a.hidden = scoredOnly.checked && a.dataset.verdict === 'same';
      if (!a.hidden) shown++;
    });
    s.querySelector('.empty-state').hidden = shown > 0;
  });
}
scoredOnly.addEventListener('change', apply);
apply();
"""


def page(data):
    e = html.escape
    ow, om = overall(here / "results/wav/mtd.md"), overall(here / "results/m4a/mtd.md")
    out = ['<title>M4A Transcript Diff</title>',
           '<meta name="claude:viewport-fit-sides" content="cover">',
           '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@400;600&display=swap">',
           f"<style>{STYLE}</style>", '<div class="page">', "<header style=\"display:grid;gap:10px\">",
           "<h1>Transcripts before and after the M4A round trip</h1>",
           "<p>Voxt's eval set, transcribed from the original WAV clips and again after encoding them as M4A "
           "(AAC, about 25 kbps) and decoding them back. Only clips whose transcript changed are listed. "
           "The error rates ignore fillers, punctuation and case.</p></header>"]
    out.append('<div class="wrap"><table class="sum"><thead><tr><th>Model</th><th>WAV</th><th>M4A</th>'
               "<th>Clips changed</th><th>Score worse</th><th>Score better</th><th>Score same</th></tr></thead><tbody>")
    for model, d in data.items():
        n = {v: sum(r["verdict"] == v for r in d["rows"]) for v in ("worse", "better", "same")}
        out.append(f"<tr><td>{e(NAMES.get(model, model))}</td><td class=num>{ow[model]}%</td><td class=num>{om[model]}%</td>"
                   f"<td class=num>{len(d['rows'])} of {d['total']}</td><td class=num>{n['worse']}</td>"
                   f"<td class=num>{n['better']}</td><td class=num>{n['same']}</td></tr>")
    out.append("</tbody></table></div>")
    out.append('<div class="controls"><label><input type="checkbox" id="scored-only"> Only clips whose score changed</label></div>')
    out.append('<div class="legend"><span><mark class="diff">highlighted</mark> where the WAV and the M4A transcripts differ</span>'
               '<span><span class="gap"></span> the other side has text here</span>'
               '<span>The badge says whether the M4A scored worse or better against the reference.</span></div>')
    for model, d in data.items():
        out.append(f'<section class="model" data-model="{e(model)}"><div class="model-head"><h2>{e(NAMES.get(model, model))}</h2>'
                   f'<span class="num">{ow[model]}% → {om[model]}%</span></div>')
        for r in d["rows"]:
            chips = "".join(
                f'<span class="chip{" minor" if minor else ""}"><span class="side">WAV</span><span class="a{"" if x else " empty"}">{e(x) if x else "nothing"}</span>'
                f'<span class="side">M4A</span><span class="b{"" if y else " empty"}">{e(y) if y else "nothing"}</span></span>'
                for x, y, minor in changes(r["wav"], r["m4a"]))
            notes = "".join(f'<span class="note">{e(n)}</span>' for n in r["notes"])
            out.append(f'<article data-verdict="{r["verdict"]}"><div class="head"><span class="clip">{e(r["clip"])}</span>'
                       f'<span class="badge {r["verdict"]}">{ {"worse": "worse", "better": "better", "same": "same score"}[r["verdict"]] }</span>'
                       f'<span class="score num">{r["ew"]}% → {r["em"]}%</span>{notes}</div>'
                       f'<div class="chips">{chips}</div><dl>'
                       f'<dt>Reference</dt><dd class="ref">{e(r["ref"])}</dd>'
                       f'<dt>WAV</dt><dd>{marked(r["wav"], r["m4a"], "wav")}</dd>'
                       f'<dt>M4A</dt><dd>{marked(r["wav"], r["m4a"], "m4a")}</dd></dl></article>')
        out.append('<p class="empty-state" hidden>No clip of this model changed its score.</p></section>')
    out.append(f"</div><script>{SCRIPT}</script>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    data = clips()
    (here / "diff.md").write_text(markdown(data))
    body = page(data)
    (here / "diff.html").write_text('<!doctype html>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n' + body)
    if len(sys.argv) > 1:  # the page without its document head, for a host that adds one
        Path(sys.argv[1]).write_text(body)
