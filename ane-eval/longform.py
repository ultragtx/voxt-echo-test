"""A short usability check on real long recordings: the first 10 minutes of one AISHELL-4 meeting
(Chinese, far field, several speakers) and one googletime episode (English, long-form talk), from
zhaochenyang20's timestamped eval sets on the Hugging Face Hub. Each runs offline and live at real time
on the Neural Engine (Nano, 2B) and on Qwen3-ASR (Voxt's GPU meetings, qwen_longform_test.go).

  prep    download and cut the excerpts into out/longform/ (16 kHz mono and stereo WAVs, references)
  ane     one Neural Engine model: offline (file mode) and live (the merged stereo stream, at real time)
  report  the Neural Engine runs and the Qwen run as Markdown

Usage:
  python -I longform.py prep
  python -I longform.py ane --bin BIN --model DIR --silero DIR --diar DIR --name nano
  python -I longform.py report
"""
import argparse
import json
import os
import re
import statistics
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ane_eval  # noqa: E402
import score  # noqa: E402

OUT = 'out/longform'
MINUTES = 10
SETS = [  # (id, dataset, file, language)
    ('aishell4', 'zhaochenyang20/AISHELL4', 'validation/audio/val_000000.flac', 'zh'),
    ('googletime', 'zhaochenyang20/googletime', 'validation/audio/val_000000.wav', 'en'),
]
SEG = re.compile(r'\[(\d+(?:\.\d+)?)\]\s*\[\s*[Ss]0*(\d+)\s*\](.*?)\[(\d+(?:\.\d+)?)\]', re.S)


def prep():
    from huggingface_hub import hf_hub_download
    os.makedirs(OUT, exist_ok=True)
    items = []
    for sid, repo, path, lang in SETS:
        src = hf_hub_download(repo, path, repo_type='dataset')
        meta = hf_hub_download(repo, 'validation/metadata.jsonl', repo_type='dataset')
        name = path.split('/')[-1]
        ref = next(json.loads(l)['transcription'] for l in open(meta, encoding='utf-8') if json.loads(l)['file_name'].endswith(name))
        turns = [{'start': float(a), 'end': float(b), 'speaker': 'S' + s, 'text': re.sub(r'\[[^\]]*\]', ' ', t).strip()}
                 for a, s, t, b in SEG.findall(ref) if float(b) > float(a)]
        # Cut at the last turn end before MINUTES that no other turn spans.
        cut = max(t['end'] for t in turns if t['end'] <= MINUTES * 60
                  and not any(u['start'] < t['end'] < u['end'] for u in turns))
        turns = [t for t in turns if t['end'] <= cut and t['text']]
        full = f'{OUT}/{sid}-full.wav'
        if not os.path.exists(full):
            subprocess.run(['afconvert', '-f', 'WAVE', '-d', 'LEI16@16000', '-c', '1', src, full], check=True)
        x = ane_eval.read_wav(full)[: int((cut + 0.5) * ane_eval.SR)]
        mono, stereo = os.path.abspath(f'{OUT}/{sid}.wav'), os.path.abspath(f'{OUT}/{sid}-stereo.wav')
        ane_eval.write_wav(mono, x)
        ane_eval.write_wav(stereo, np.stack([np.zeros_like(x), x], 1).reshape(-1), channels=2)  # microphone silent
        items.append({'id': sid, 'lang': lang, 'wav': mono, 'stereo': stereo, 'dur': len(x) / ane_eval.SR,
                      'turns': turns, 'ref': ane_eval.join_text([t['text'] for t in turns]),
                      'source': f'{repo} {path}'})
        print(sid, f'{len(x) / ane_eval.SR:.0f} s', len(turns), 'turns', len({t["speaker"] for t in turns}), 'speakers')
    json.dump(items, open(f'{OUT}/items.json', 'w'), ensure_ascii=False, indent=1)


def ane(args):
    items = json.load(open(f'{OUT}/items.json'))
    args.out = OUT
    os.makedirs(f'{OUT}/data', exist_ok=True)
    texts, busy, _ = ane_eval.file_mode(args, items, OUT)
    res = {'name': args.name, 'items': []}
    srv = ane_eval.Serve(args)
    for k, it in enumerate(items):
        print('live:', it['id'], flush=True)
        r = ane_eval.play(srv, [dict(it, wav=it['stereo'])], k + 1, stereo=True, realtime=True)[0]
        text, tf = ane_eval.final_of(r)
        ps = ane_eval.pieces_of(r)
        sc = ane_eval.meeting_scores(it, ps, text)
        res['items'].append({'id': it['id'], 'offline': {'text': texts.get(it['id'], ''), 'busy': busy.get(it['id'])},
                             'live': {'text': text, 'pieces': ps, 'finish': tf - r['finish'], 'duty': r['duty'],
                                      'cpcer': sc['cpcer'], 'speakers': sc['hyp_speakers'], 'ref_speakers': sc['ref_speakers']}})
    srv.close()
    json.dump(res, open(f'{OUT}/{args.name}.json', 'w'), ensure_ascii=False, indent=1)


def segments():
    """The sentences Nano's live run committed, each as its own WAV (out/longform/segs/), for timing one
    recognition per sentence on every model with the same audio."""
    items = {it['id']: it for it in json.load(open(f'{OUT}/items.json'))}
    os.makedirs(f'{OUT}/segs', exist_ok=True)
    rows = []
    for x in json.load(open(f'{OUT}/nano.json'))['items']:
        it = items[x['id']]
        audio = ane_eval.read_wav(it['wav'])
        for k, p in enumerate(x['live']['pieces']):
            a, b = int(p['start'] * ane_eval.SR), int(p['end'] * ane_eval.SR)
            if b - a < ane_eval.SR // 2:
                continue
            wav = os.path.abspath(f'{OUT}/segs/{x["id"]}-{k:03d}.wav')
            ane_eval.write_wav(wav, audio[a:b])
            rows.append({'id': f'{x["id"]}-{k:03d}', 'wav': wav, 'lang': it['lang'], 'dur': (b - a) / ane_eval.SR})
    with open(f'{OUT}/segs.jsonl', 'w') as f:
        for r in rows:
            f.write(json.dumps(r) + '\n')
    print(len(rows), 'sentences', f'{sum(r["dur"] for r in rows):.0f} s')


def ane_segs(args):
    """One file-mode recognition per whole recording and per sentence, timed by when each result line arrives (from the previous
    line; the first from the ready line), so the time includes Silero and reading the WAV, as Qwen's does."""
    import time
    rows = json.load(open(f'{OUT}/items.json')) + [json.loads(l) for l in open(f'{OUT}/segs.jsonl')]
    man = f'{OUT}/segs-manifest.jsonl'
    with open(man, 'w') as f:
        for r in rows:
            f.write(json.dumps({'id': r['id'], 'wav': r['wav'], 'lang': r['lang']}) + '\n')
    p = subprocess.Popen([args.bin, 'file', args.model, man, args.silero], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    sec, last = {}, None
    for line in p.stdout:
        now = time.monotonic()
        o = json.loads(line)
        if o.get('ev') != 'ready' and last is not None and 'id' in o:
            sec[o['id']] = now - last
        last = now
    p.wait()
    json.dump({'name': args.name, 'sec': sec}, open(f'{OUT}/segs-{args.name}.json', 'w'), indent=1)


def rate(ref, hyp):
    e, n = score.compare(ref, hyp)
    return e / n


def fmt(s):
    return f'{s * 1000:.0f} ms' if s < 1 else f'{s:.1f} s'


def pct(xs, q):
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


LABEL = {'nano': 'Cohere Nano, Neural Engine', '2b': 'Cohere 2B, Neural Engine', 'qwen': 'Qwen3-ASR 1.7B, GPU'}


def report():
    items = {it['id']: it for it in json.load(open(f'{OUT}/items.json'))}
    segs = {json.loads(l)['id']: json.loads(l) for l in open(f'{OUT}/segs.jsonl')} if os.path.exists(f'{OUT}/segs.jsonl') else {}
    runs = {n: json.load(open(f'{OUT}/{n}.json')) for n in LABEL if os.path.exists(f'{OUT}/{n}.json')}
    times = {n: json.load(open(f'{OUT}/segs-{n}.json'))['sec'] for n in LABEL if os.path.exists(f'{OUT}/segs-{n}.json')}
    out = ['# Real recordings, 10 minutes each', '',
           'A short usability check, not a benchmark: one excerpt per language, one run each, on an Apple M1 Max. '
           'Made by `longform.py` and `qwen_longform_test.go`.', '']
    for it in items.values():
        out.append(f'- **{it["id"]}**: {it["source"]}, the first {it["dur"] / 60:.1f} min, {len(it["turns"])} turns, '
                   f'{len({t["speaker"] for t in it["turns"]})} speakers, language {it["lang"]}.')
    if times:
        d = sorted(x['dur'] for x in segs.values())
        out += ['', '## Model compute', '',
                f'Each model recognises the same {len(segs)} sentences one at a time (the sentences Nano\'s live run '
                f'committed, {d[0]:.1f}–{d[-1]:.1f} s, median {statistics.median(d):.1f} s), then each 10 min recording '
                'whole. A sentence\'s time is one recognition from its audio to its text, Silero included: '
                '`voxtnew-ane file` on the Neural Engine, one warm `Transcribe` on Qwen. This is what recognising the '
                'open sentence costs in a live meeting, whatever decides where sentences end.', '',
                '| system | per sentence, median | p90 | max | ' + ' | '.join(f'{k}, 10 min whole' for k in items) + ' |',
                '|---|---|---|---|' + '---|' * len(items)]
        for n, sec in times.items():
            xs = [sec[k] for k in segs if k in sec]
            whole = []
            qwen_whole = {x['id']: x['offline']['sec'] for x in runs.get('qwen', {}).get('items', [])}
            for k in items:
                w = qwen_whole.get(k) if n == 'qwen' else sec.get(k)
                whole.append(f'{w:.1f} s ({items[k]["dur"] / w:.0f}× real time)' if w else '')
            out.append(f'| {LABEL[n]} | {fmt(statistics.median(xs))} | {fmt(pct(xs, 0.9))} | {fmt(max(xs))} | ' + ' | '.join(whole) + ' |')
    rows = []
    for n, r in runs.items():
        for x in r['items']:
            it = items[x['id']]
            live = x['live']
            spk = f'{live["cpcer"] * 100:.1f}% ({live["speakers"]} of {live["ref_speakers"]})' if 'cpcer' in live else ''
            rows.append(f'| {x["id"]} ({it["lang"]}) | {LABEL[n]} | {100 * rate(it["ref"], x["offline"]["text"]):.1f}% | '
                        f'{100 * rate(it["ref"], live["text"]):.1f}% | {spk} |')
    rows.sort()
    out += ['', '## Accuracy, offline and live', '',
            'Offline is a whole recording at once (`voxtnew-ane file`; one `Transcribe` on Qwen). Live sends 100 ms at '
            'a time at real time. On the Neural Engine, live is the merged stereo stream with Silero and Nemotron 3 '
            '(the recording as the system track, the microphone silent). On Qwen it is the meeting track\'s '
            '`meeting.Live`, as Voxt\'s GPU meetings run it. Qwen\'s speaker labels come from MOSS in the final pass, '
            'which this does not run. Error rates are characters for Chinese and words for English, scored as Voxt '
            'scores them. cpCER (speakers found of the reference\'s) is on the live pieces.', '',
            '| recording | system | offline | live | live cpCER (speakers) |', '|---|---|---|---|---|'] + rows
    print('\n'.join(out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('prep')
    a = sub.add_parser('ane')
    for k in ('bin', 'model', 'silero', 'diar', 'name'):
        a.add_argument('--' + k, required=True)
    sub.add_parser('report')
    sub.add_parser('segments')
    g = sub.add_parser('ane-segs')
    for k in ('bin', 'model', 'silero', 'name'):
        g.add_argument('--' + k, required=True)
    args = ap.parse_args()
    {'prep': prep, 'ane': lambda: ane(args), 'report': report, 'segments': segments,
     'ane-segs': lambda: ane_segs(args)}[args.cmd]()


if __name__ == '__main__':
    main()
