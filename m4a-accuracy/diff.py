"""Writes diff.md: each clip whose transcript changed between results/wav and results/m4a."""

import difflib
import json
import re
import sys
from pathlib import Path

here = Path(__file__).parent
wav = json.loads((here / "results/wav/texts.json").read_text())
m4a = json.loads((here / "results/m4a/texts.json").read_text())


def tokens(s):
    # Chinese characters one by one, other words whole, punctuation kept.
    return re.findall(r"[一-鿿]|[A-Za-z0-9'.:]+|[^\sA-Za-z0-9一-鿿]", s)


def inline(a, b):
    out = []
    ta, tb = tokens(a), tokens(b)
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ta, tb, autojunk=False).get_opcodes():
        if op == "equal":
            out.append(" ".join(ta[i1:i2]))
            continue
        if i2 > i1:
            out.append("~~" + " ".join(ta[i1:i2]) + "~~")
        if j2 > j1:
            out.append("**" + " ".join(tb[j1:j2]) + "**")
    s = " ".join(out)
    s = re.sub(r" (?=[一-鿿，。、？！：])|(?<=[一-鿿，。、？！：]) ", "", s)
    return re.sub(r" (?=[,.?!:;])", "", s)


lines = ["# Transcripts that changed after the M4A round trip", ""]
lines.append("~~Struck~~ is the WAV's transcript, **bold** the M4A's. Rounds of one input gave the same text unless noted.")
for model in wav["texts"]:
    lines += ["", f"## {model}", ""]
    same = changed = 0
    for clip, runs in wav["texts"][model].items():
        a, b = runs[0], m4a["texts"][model][clip][0]
        note = []
        if len(set(runs)) > 1:
            note.append("WAV rounds differ")
        if len(set(m4a["texts"][model][clip])) > 1:
            note.append("M4A rounds differ")
        if a == b and not note:
            same += 1
            continue
        changed += 1
        lines += [f"### {clip}" + (f" ({', '.join(note)})" if note else ""), "",
                  f"- Reference: {wav['refs'][clip]}", f"- Diff: {inline(a, b)}", ""]
    lines.append(f"{same} clips identical, {changed} changed.")
(here / "diff.md").write_text("\n".join(lines) + "\n")
sys.stdout.write("\n".join(lines) + "\n")
