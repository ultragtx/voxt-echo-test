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
WORD = re.compile(rf"\s*([{CJK}]|[A-Za-z0-9']+|[^\sA-Za-z0-9{CJK}])")
# As Voxt's eval scores (internal/eval/score.go): fillers and "percent" aside, English numbers as digits.
FILLERS = {"嗯", "呃", "额", "啊", "唔", "um", "uh", "er", "erm", "ah", "hmm"}
NUMBERS = {w: str(i) for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen twenty".split())}
NUMBERS.update({w: str(10 * i) for i, w in enumerate("thirty forty fifty sixty seventy eighty ninety".split(), 3)})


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


def key(tok):
    """tok as the eval compares it, or None when the eval skips it."""
    k = tok.lower().strip("'")
    if not re.match(rf"[\w{CJK}]", k):
        return None
    k = NUMBERS.get(k, k)
    return None if k in FILLERS or k == "percent" else k


def against(hyp, ref):
    """hyp's tokens aligned with ref's as the eval scores: the wrong ones, and the ref words missing before a token."""
    hi = [i for i, (_, t) in enumerate(hyp) if key(t)]
    ri = [j for j, (_, t) in enumerate(ref) if key(t)]
    sm = difflib.SequenceMatcher(None, [key(hyp[i][1]) for i in hi], [key(ref[j][1]) for j in ri], autojunk=False)
    wrong, missing = set(), {}
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op == "insert":  # ref tokens the hyp left out
            missing[hi[a1] if a1 < len(hi) else len(hyp)] = spaced([ref[j] for j in ri[b1:b2]])
        elif op != "equal":
            wrong.update(hi[a1:a2])
    return wrong, missing


WIDE = str.maketrans("，。：；？！、（）", ",.:;?!,()")


def loose(tok):
    return NUMBERS.get(tok.lower(), tok.lower()).translate(WIDE)


def places(hyp, ref):
    """Where each of hyp's tokens is in ref, punctuation and fillers included: a set of ref tokens, or an int, the ref
    position a token with no counterpart would go before."""
    sm = difflib.SequenceMatcher(None, [loose(t) for _, t in hyp], [loose(t) for _, t in ref], autojunk=False)
    out = {}
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        for a in range(a1, a2):
            out[a] = {b1 + a - a1} if op == "equal" else set(range(b1, b2)) if b2 > b1 else b1
    return out


def spans(toks, classes, before, lo=0, hi=None):
    """toks[lo:hi] as HTML, runs of one class in one span, with markers before some tokens."""
    hi = len(toks) if hi is None else hi
    out, run, cur = [], [], None

    def flush():
        if run:
            text = html.escape("".join(ws + t for ws, t in run))
            lead = len(run[0][0])
            out.append(text[:lead] + (f'<span class="{cur}">{text[lead:]}</span>' if cur else text[lead:]))
            run.clear()

    for i in range(lo, hi + 1):
        mark = before.get(i, "") if i < hi or hi == len(toks) else ""
        c = classes.get(i, "")
        if mark or c != cur or i == hi:
            flush()
            cur = c
        out.append(mark)
        if i < hi:
            run.append(toks[i] if i > lo else ("", toks[i][1]))
    flush()
    text = "".join(out).strip()
    return ("… " if lo > 0 else "") + text + (" …" if hi < len(toks) else "")


GAP = '<span class="gap" title="the other text has words here">∅</span>'
LONG = 80  # tokens: a longer clip shows each change in an excerpt
CONTEXT = 6  # tokens on each side of an excerpt's change


def miss(text):
    return f'<span class="miss" title="missing: {html.escape(text)}">{html.escape(text)}</span>'


def rendered(ref, a, b):
    """The reference, the WAV's and the M4A's transcript as HTML (whole, and an excerpt per change), and the changed spans."""
    tr, ta, tb, ops = tokens(ref), *opcodes(a, b)
    changed = [op for op in ops if op[0] != "equal"]
    toks = {"ref": tr, "wav": ta, "m4a": tb}
    diff = {"wav": set(), "m4a": set()}
    gaps = {"ref": set(), "wav": set(), "m4a": set()}
    for _, i1, i2, j1, j2 in changed:
        diff["wav"].update(range(i1, i2))
        diff["m4a"].update(range(j1, j2))
        if i1 == i2:
            gaps["wav"].add(i1)
        if j1 == j2:
            gaps["m4a"].add(j1)
    classes, before, where, wrong = {}, {}, {}, {}
    ref_hl = set()
    for side in ("wav", "m4a"):
        wrong[side], missing = against(toks[side], tr)
        where[side] = places(toks[side], tr)
        for i in diff[side]:
            w = where[side][i]
            if isinstance(w, set):
                ref_hl |= w
            else:
                gaps["ref"].add(w)
        classes[side] = {i: " ".join(c for c, on in (("diff", i in diff[side]), ("wrong", i in wrong[side])) if on)
                         for i in range(len(toks[side])) if i in diff[side] or i in wrong[side]}
        before[side] = {i: (miss(missing[i]) if i in missing else "") + (GAP if i in gaps[side] else "")
                        for i in set(missing) | gaps[side]}
    classes["ref"] = {j: "diff" for j in ref_hl}
    before["ref"] = {j: GAP for j in gaps["ref"] - ref_hl}
    whole = {k: spans(toks[k], classes[k], before[k]) for k in toks}

    excerpts = []
    if len(tr) > LONG:
        windows = []
        for _, i1, i2, j1, j2 in changed:
            w = [max(0, i1 - CONTEXT), min(len(ta), i2 + CONTEXT), max(0, j1 - CONTEXT), min(len(tb), j2 + CONTEXT)]
            if windows and w[0] <= windows[-1][1]:
                windows[-1][1], windows[-1][3] = max(windows[-1][1], w[1]), max(windows[-1][3], w[3])
            else:
                windows.append(w)
        for wl, wh, ml, mh in windows:
            pos = []
            for side, lo, hi in (("wav", wl, wh), ("m4a", ml, mh)):
                for i in range(lo, hi):
                    w = where[side][i]
                    pos += list(w) if isinstance(w, set) else [w]
            rl, rh = min(pos), min(len(tr), max(pos) + 1)
            excerpts.append({"ref": spans(tr, classes["ref"], before["ref"], rl, rh),
                             "wav": spans(ta, classes["wav"], before["wav"], wl, wh),
                             "m4a": spans(tb, classes["m4a"], before["m4a"], ml, mh)})

    chips = []
    for _, i1, i2, j1, j2 in changed:
        x, y = spaced(ta[i1:i2]), spaced(tb[j1:j2])
        chips.append((x, y, norm(x) == norm(y),
                      any(i in wrong["wav"] for i in range(i1, i2)), any(j in wrong["m4a"] for j in range(j1, j2))))
    return whole, excerpts, chips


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
  --hl-bg: #ffd44d; --hl-ink: #2e2300; --wrong-bg: #d92d20; --wrong-ink: #ffffff;
  --worse: #b42318; --better: #127a45; --same: #6b7280;
  --sans: "IBM Plex Sans", "PingFang SC", "Hiragino Sans GB", "Noto Sans SC", system-ui, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace;
}
@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
    color-scheme: dark;
    --bg: #12151a; --surface: #1a1e25; --ink: #e6e9ee; --muted: #9aa3b0; --line: #2c323c;
    --accent: #79aef0;
    --hl-bg: #9c7a00; --hl-ink: #fffbea; --wrong-bg: #e5484d; --wrong-ink: #ffffff;
    --worse: #ff8a7a; --better: #6fd6a0; --same: #9aa3b0;
  }
}
:root[data-theme="dark"] {
  color-scheme: dark;
  --bg: #12151a; --surface: #1a1e25; --ink: #e6e9ee; --muted: #9aa3b0; --line: #2c323c;
  --accent: #79aef0;
  --hl-bg: #9c7a00; --hl-ink: #fffbea; --wrong-bg: #e5484d; --wrong-ink: #ffffff;
  --worse: #ff8a7a; --better: #6fd6a0; --same: #9aa3b0;
}
[hidden] { display: none !important; }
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
.tabs { display: flex; gap: 4px; background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 3px; }
.tabs button { font: inherit; border: 0; background: none; color: var(--muted); padding: 5px 12px; border-radius: 6px; cursor: pointer; }
.tabs button[aria-pressed="true"] { background: var(--accent); color: var(--surface); }
button:focus-visible, input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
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
.chip .wrong { background: var(--wrong-bg); color: var(--wrong-ink); }
.chip .side { font-size: 11px; color: var(--muted); letter-spacing: .04em; }
.chip .empty { color: var(--muted); font-style: italic; background: none; }
dl { margin: 0; display: grid; grid-template-columns: 5.5em 1fr; gap: 6px 12px; }
dt { font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); padding-top: 3px; }
dd { margin: 0; overflow-wrap: anywhere; line-height: 1.9; }
dd.ref { color: var(--muted); }
mark { border-radius: 3px; padding: 0 2px; }
mark.diff, .t .diff { background: var(--hl-bg); color: var(--hl-ink); border-radius: 3px; padding: 1px 2px; font-weight: 600; }
.t .wrong, .legend .shared { color: var(--worse); }
.t .diff.wrong, mark.diff.wrong { background: var(--wrong-bg); color: var(--wrong-ink); }
.miss { color: var(--worse); border: 1.5px dashed var(--worse); border-radius: 3px; padding: 0 3px; margin: 0 2px; font-size: .92em; }
.miss::before { content: "missing: "; font-size: .8em; opacity: .8; }
.excerpts { display: grid; gap: 10px; }
.excerpts dl { border-left: 3px solid var(--line); padding-left: 10px; }
details summary { cursor: pointer; color: var(--muted); font-size: 13px; }
details[open] summary { margin-bottom: 8px; }
.gap { background: var(--hl-bg); color: var(--hl-ink); border-radius: 3px; padding: 0 4px; margin: 0 2px; font-weight: 600; font-size: .85em; }
.empty-state { color: var(--muted); font-size: 14px; }
@media (max-width: 520px) { dl { grid-template-columns: 1fr; } dt { padding-top: 0; } }
"""

SCRIPT = """
const tabs = document.querySelectorAll('.tabs button');
const models = document.querySelectorAll('section.model');
const scoredOnly = document.getElementById('scored-only');
function apply() {
  const want = document.querySelector('.tabs button[aria-pressed="true"]').dataset.model;
  models.forEach(s => {
    s.hidden = s.dataset.model !== want;
    let shown = 0;
    s.querySelectorAll('article').forEach(a => {
      a.hidden = scoredOnly.checked && a.dataset.verdict === 'same';
      if (!a.hidden) shown++;
    });
    s.querySelector('.empty-state').hidden = shown > 0;
  });
}
tabs.forEach(b => b.addEventListener('click', () => {
  tabs.forEach(x => x.setAttribute('aria-pressed', x === b ? 'true' : 'false'));
  apply();
}));
scoredOnly.addEventListener('change', apply);
apply();
"""


def triple(t):
    return (f'<dl class="t"><dt>Reference</dt><dd class="ref">{t["ref"]}</dd>'
            f'<dt>WAV</dt><dd>{t["wav"]}</dd><dt>M4A</dt><dd>{t["m4a"]}</dd></dl>')


def body(whole, excerpts):
    if not excerpts:
        return triple(whole)
    return (f'<div class="excerpts">{"".join(triple(x) for x in excerpts)}</div>'
            f'<details><summary>Full transcripts</summary>{triple(whole)}</details>')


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
    out.append('<div class="controls"><div class="tabs" role="group" aria-label="Model">')
    for i, model in enumerate(data):
        out.append(f'<button type="button" id="tab-{i}" data-model="{e(model)}" aria-pressed="{"true" if i == 0 else "false"}">{e(NAMES.get(model, model))}</button>')
    out.append('</div><label><input type="checkbox" id="scored-only"> Only clips whose score changed</label></div>')
    out.append('<div class="legend">'
               '<span><mark class="diff">yellow</mark> the WAV and the M4A differ here, and the reference there</span>'
               '<span><mark class="diff wrong">red</mark> differs and is wrong against the reference</span>'
               '<span><span class="shared">red text</span> wrong in both</span>'
               '<span><span class="miss">word</span> a reference word left out</span>'
               '<span><span class="gap">∅</span> the other text has words here</span>'
               '<span>Punctuation, case and fillers do not count as wrong.</span></div>')
    for model, d in data.items():
        out.append(f'<section class="model" data-model="{e(model)}"><div class="model-head"><h2>{e(NAMES.get(model, model))}</h2>'
                   f'<span class="num">{ow[model]}% → {om[model]}%</span></div>')
        for r in d["rows"]:
            rows, excerpts, spans_ = rendered(r["ref"], r["wav"], r["m4a"])
            chips = "".join(
                f'<span class="chip{" minor" if minor else ""}">'
                f'<span class="side">WAV</span><span class="a{" wrong" if xw else ""}{"" if x else " empty"}">{e(x) if x else "nothing"}</span>'
                f'<span class="side">M4A</span><span class="b{" wrong" if yw else ""}{"" if y else " empty"}">{e(y) if y else "nothing"}</span></span>'
                for x, y, minor, xw, yw in spans_)
            notes = "".join(f'<span class="note">{e(n)}</span>' for n in r["notes"])
            out.append(f'<article data-verdict="{r["verdict"]}"><div class="head"><span class="clip">{e(r["clip"])}</span>'
                       f'<span class="badge {r["verdict"]}">{ {"worse": "worse", "better": "better", "same": "same score"}[r["verdict"]] }</span>'
                       f'<span class="score num">{r["ew"]}% → {r["em"]}%</span>{notes}</div>'
                       f'<div class="chips">{chips}</div>{body(rows, excerpts)}</article>')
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
