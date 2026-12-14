"""Power-saving meetings on the Neural Engine, measured on voxtnew-ane with Voxt's own eval set
(Voxt/testdata/eval: synthesised speech in five voices).

  run     one model: offline (file mode) and live (serve, audio sent at real time), writes OUT/NAME.json
  report  the runs as Markdown tables

Usage:
  python -I ane_eval.py run --voxt VOXT --bin BIN --model DIR --silero DIR --diar DIR --name nano --out out
  python -I ane_eval.py report out/nano.json out/2b.json
"""
import argparse
import json
import os
import platform
import statistics
import subprocess
import sys
import threading
import time
import wave

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import score  # noqa: E402

SR = 16000
CHUNK = 0.1          # live: 100 ms of audio per frame, sent once it has been "captured"
GAP = 0.8            # silence between turns, as Voxt's long clips
ME = 'Vivian'        # the local user's voice in the meetings; the other voices are the remote side
ECHO_GAIN, ECHO_DELAY = 0.3, 32  # speakers' echo in the microphone: 0.3, 2 ms (a MacBook's built-in speakers)


# ---------- the eval set ----------

def read_wav(path):
    w = wave.open(path)
    assert w.getframerate() == SR and w.getnchannels() == 1 and w.getsampwidth() == 2, path
    return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32)


def write_wav(path, x, channels=1):
    w = wave.open(path, 'wb')
    w.setnchannels(channels)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(np.clip(np.round(x), -32768, 32767).astype('<i2').tobytes())
    w.close()


def join_text(parts):
    out = ''
    for p in parts:
        if out and ord(out[-1]) < 0x80:
            out += ' '
        out += p
    return out


def load_set(voxt):
    d = f'{voxt}/testdata/eval'
    spec = json.load(open(f'{d}/clips.json', encoding='utf-8'))
    clips = {c['id']: dict(c, wav=f'{d}/{c["id"]}.wav') for c in spec['clips']}
    return clips, spec['long']


def make_data(voxt, out):
    """Long clips (Voxt's), and two meetings built from the clips: the remote voices on the system
    track, Vivian (the local user) on the microphone, with and without the speakers' echo."""
    clips, longs = load_set(voxt)
    data = f'{out}/data'
    os.makedirs(data, exist_ok=True)
    items = {'clips': [], 'long': [], 'meeting': []}
    for c in clips.values():
        items['clips'].append({'id': c['id'], 'set': c['set'], 'lang': c['lang'], 'wav': c['wav'], 'ref': c['text']})
    gap = np.zeros(int(GAP * SR), np.float32)
    for l in longs:
        parts = []
        for i, cid in enumerate(l['of']):
            parts += ([gap] if i else []) + [read_wav(clips[cid]['wav'])]
        wav = f'{data}/{l["id"]}.wav'
        write_wav(wav, np.concatenate(parts))
        items['long'].append({'id': l['id'], 'lang': l['lang'], 'wav': wav, 'dur': sum(map(len, parts)) / SR,
                              'ref': join_text([clips[c]['text'] for c in l['of']])})
    me = [c for c in clips.values() if c['voice'] == ME]
    remote = [c for c in clips.values() if c['voice'] != ME]
    order = []
    while me or remote:  # two remote turns, then one of the local user's
        order += remote[:2] + me[:1]
        remote, me = remote[2:], me[1:]
    mic, sysx, turns, at = [], [], [], 0
    for c in order:
        x = read_wav(c['wav'])
        mine = c['voice'] == ME
        mic.append(x if mine else np.zeros_like(x))
        sysx.append(np.zeros_like(x) if mine else x)
        turns.append({'start': at / SR, 'end': (at + len(x)) / SR, 'speaker': 'me' if mine else c['voice'], 'text': c['text']})
        at += len(x) + len(gap)
        mic.append(gap)
        sysx.append(gap)
    mic, sysx = np.concatenate(mic), np.concatenate(sysx)
    echo = np.zeros_like(sysx)
    echo[ECHO_DELAY:] = ECHO_GAIN * sysx[:-ECHO_DELAY]
    write_wav(f'{data}/meeting-system.wav', sysx)
    for name, m in (('meeting-headphones', mic), ('meeting-speakers', mic + echo)):
        st = f'{data}/{name}.wav'
        write_wav(st, np.stack([m, sysx], 1).reshape(-1), channels=2)
        write_wav(f'{data}/{name}-mic.wav', m)
        items['meeting'].append({'id': name, 'lang': 'zh', 'wav': st, 'turns': turns,
                                 'mic': f'{data}/{name}-mic.wav', 'system': f'{data}/meeting-system.wav',
                                 'ref': join_text([t['text'] for t in turns])})
    return items


# ---------- voxtnew-ane ----------

def frame(op, stream, payload=b''):
    return op.encode() + bytes([stream]) + len(payload).to_bytes(4, 'little') + payload


class Serve:
    """A voxtnew-ane serve process; events are kept per stream with their arrival times."""

    def __init__(self, args):
        cmd = [args.bin, 'serve', args.model, args.silero, args.diar]
        t0 = time.monotonic()
        self.p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        self.events, self.notes, self.lock = {}, [], threading.Lock()
        self.ready = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()
        threading.Thread(target=self._err, daemon=True).start()
        if not self.ready.wait(900):
            raise SystemExit('voxtnew-ane: no ready event')
        self.load = time.monotonic() - t0

    def _read(self):
        for line in self.p.stdout:
            ev = json.loads(line)
            ev['t'] = time.monotonic()
            if ev['ev'] == 'ready':
                self.info = ev
                self.ready.set()
                continue
            with self.lock:
                self.events.setdefault(ev.get('stream'), []).append(ev)

    def _err(self):
        for line in self.p.stderr:
            self.notes.append(line.decode(errors='replace').rstrip())

    def send(self, data):
        self.p.stdin.write(data)
        self.p.stdin.flush()

    def done(self, stream):
        with self.lock:
            return any(e['ev'] in ('final', 'error') for e in self.events.get(stream, []))

    def duty(self, stream):
        for n in self.notes:
            if n.startswith(f'stream {stream}: '):
                return dict(kv.split('=', 1) for kv in n.split(': ', 1)[1].split())
        return {}

    def close(self):
        self.p.stdin.close()
        self.p.wait()


def stream_audio(item, stereo):
    w = wave.open(item['wav'])
    return w.readframes(w.getnframes()), (4 if stereo else 2)


def play(srv, items, first_id, stereo, realtime):
    """Plays items at once on streams first_id…, at real time (or as fast as possible), and waits
    for their final events. Returns per stream: the start time, when Finish was sent, the events."""
    op = 'S' if stereo else 'A'
    runs = []
    for k, it in enumerate(items):
        pcm, width = stream_audio(it, stereo)
        runs.append({'id': first_id + k, 'pcm': pcm, 'step': int(CHUNK * SR) * width, 'at': 0, 'finish': None})
        srv.send(frame('O', first_id + k, it['lang'].encode()))
    t0 = time.monotonic()
    n = 0
    while any(r['finish'] is None for r in runs):
        n += 1
        if realtime:
            time.sleep(max(0.0, t0 + n * CHUNK - time.monotonic()))
        buf = b''
        for r in runs:
            if r['finish'] is not None:
                continue
            if r['at'] < len(r['pcm']):
                buf += frame(op, r['id'], r['pcm'][r['at']:r['at'] + r['step']])
                r['at'] += r['step']
            if r['at'] >= len(r['pcm']):
                buf += frame('F', r['id'])
                r['finish'] = time.monotonic()
        srv.send(buf)
    deadline = time.monotonic() + 600
    while not all(srv.done(r['id']) for r in runs) and time.monotonic() < deadline:
        time.sleep(0.05)
    time.sleep(0.2)  # the stream's summary line follows its final event
    out = []
    for r in runs:
        with srv.lock:
            evs = list(srv.events.get(r['id'], []))
        out.append({'t0': t0, 'finish': r['finish'], 'events': evs, 'duty': srv.duty(r['id'])})
    return out


def pieces_of(run):
    """The pieces' own text (each piece's event holds all final sentences so far) and timings."""
    out, prev = [], ''
    for ev in run['events']:
        if ev['ev'] == 'piece':
            text = ev['text'][len(prev):].strip() if ev['text'].startswith(prev) else ev['text']
            prev = ev['text']
            out.append({'start': ev['start'], 'end': ev['end'], 'text': text, 'speaker': ev.get('speaker'),
                        'me': ev.get('me'), 'lag': ev['t'] - run['t0'] - ev['end']})
    return out


def final_of(run):
    for ev in run['events']:
        if ev['ev'] == 'final':
            return ev['text'], ev['t']
        if ev['ev'] == 'error':
            raise SystemExit(f'stream error: {ev}')
    raise SystemExit('no final event')


def file_mode(args, items, out):
    man = f'{out}/data/manifest-{args.name}.jsonl'
    with open(man, 'w') as f:
        for it in items:
            f.write(json.dumps({'id': it['id'], 'wav': it['wav'], 'lang': it['lang']}) + '\n')
    t0 = time.monotonic()
    r = subprocess.run([args.bin, 'file', args.model, man, args.silero], capture_output=True, text=True)
    wall = time.monotonic() - t0
    texts = {}
    for line in r.stdout.splitlines():
        o = json.loads(line)
        if 'id' in o:
            texts[o['id']] = o.get('text', '')
    busy = {}
    for n in r.stderr.splitlines():
        if n.startswith('stream ') and 'busy=' in n:
            sid = n.split(':', 1)[0][len('stream '):]
            busy[sid] = float(n.split('busy=')[1].split('s')[0])
    return texts, busy, wall


# ---------- scoring ----------

def rate(pairs):
    e = n = 0
    for ref, hyp in pairs:
        a, b = score.compare(ref, hyp)
        e, n = e + a, n + b
    return e / n if n else 0.0


def meeting_scores(item, pieces, text):
    turns = item['turns']
    ref = {}
    for t in turns:
        ref[t['speaker']] = join_text([ref.get(t['speaker'], ''), t['text']]) if t['speaker'] in ref else t['text']
    hyp = {}
    for p in pieces:
        k = 'me' if p['me'] else f'spk{p["speaker"]}'
        hyp[k] = join_text([hyp[k], p['text']]) if k in hyp else p['text']
    e, n, mapping = score.cp(ref, hyp)

    def turn_of(p):
        ov = [(min(p['end'], t['end']) - max(p['start'], t['start']), i) for i, t in enumerate(turns)]
        o, i = max(ov)
        return turns[i] if o > 0 else None
    me_pieces = [p for p in pieces if p['me']]
    me_right = sum(1 for p in me_pieces if (t := turn_of(p)) and t['speaker'] == 'me')
    me_turns = [t for t in turns if t['speaker'] == 'me']
    found = sum(1 for t in me_turns if any(p['me'] and turn_of(p) is t for p in pieces))
    return {'cer': rate([(item['ref'], text)]), 'cpcer': e / n, 'ref_speakers': len(ref),
            'hyp_speakers': len(hyp), 'me_pieces': len(me_pieces), 'me_right': me_right,
            'me_turns': len(me_turns), 'me_found': found, 'mapping': mapping}


def lag_stats(pieces):
    lags = sorted(p['lag'] for p in pieces)
    return (statistics.median(lags), lags[-1]) if lags else (0.0, 0.0)


# ---------- run / report ----------

def chip():
    try:
        return subprocess.run(['sysctl', '-n', 'machdep.cpu.brand_string'], capture_output=True, text=True).stdout.strip()
    except OSError:
        return platform.machine()


def run(args):
    os.makedirs(args.out, exist_ok=True)
    items = make_data(args.voxt, args.out)
    res = {'name': args.name, 'model': args.model, 'chip': chip(), 'macos': platform.mac_ver()[0],
           'date': time.strftime('%Y-%m-%d %H:%M'), 'bin': args.bin}

    # Offline: file mode (the final pass sends a track's whole audio at once, then Finish).
    print('offline: file mode', flush=True)
    tracks = [{'id': f'{m["id"]}:{k}', 'wav': m[k], 'lang': m['lang']} for m in items['meeting'] for k in ('mic', 'system')]
    texts, busy, wall = file_mode(args, items['clips'] + items['long'] + tracks, args.out)
    res['clips'] = [{**{k: it[k] for k in ('id', 'set', 'lang', 'ref')}, 'hyp': texts.get(it['id'], ''),
                     'busy': busy.get(it['id'])} for it in items['clips']]
    res['long_offline'] = [{'id': it['id'], 'ref': it['ref'], 'hyp': texts.get(it['id'], ''), 'busy': busy.get(it['id'])}
                           for it in items['long']]
    res['file_wall'] = wall

    srv = Serve(args)
    res['load'] = srv.load
    res['ready'] = srv.info
    sid = 1

    # Live, one stream per track: the two long clips at once, at real time.
    print('live: long-zh and long-all at once, real time', flush=True)
    runs = play(srv, items['long'], sid, stereo=False, realtime=True)
    sid += len(runs)
    res['long_live'] = []
    for it, r in zip(items['long'], runs):
        text, tf = final_of(r)
        ps = pieces_of(r)
        res['long_live'].append({'id': it['id'], 'dur': it['dur'], 'ref': it['ref'], 'hyp': text, 'pieces': ps,
                                 'finish_to_final': tf - r['finish'], 'duty': r['duty']})

    # Merged meetings: one stereo stream (mic left, system right), Silero and Nemotron 3.
    res['meetings'] = []
    for it in items['meeting']:
        row = {'id': it['id'], 'dur': it['turns'][-1]['end']}
        ref_me = join_text([t['text'] for t in it['turns'] if t['speaker'] == 'me'])
        ref_them = join_text([t['text'] for t in it['turns'] if t['speaker'] != 'me'])
        mic, sys_ = texts.get(it['id'] + ':mic', ''), texts.get(it['id'] + ':system', '')
        e1, n1 = score.compare(ref_me, mic)
        e2, n2 = score.compare(ref_them, sys_)
        row['tracks'] = {'mic': mic, 'system': sys_, 'mic_rate': e1 / n1, 'system_rate': e2 / n2, 'rate': (e1 + e2) / (n1 + n2)}
        for mode, realtime in (('offline', False), ('live', True)):
            print(f'{mode}: {it["id"]}', flush=True)
            r = play(srv, [it], sid, stereo=True, realtime=realtime)[0]
            sid += 1
            text, tf = final_of(r)
            ps = pieces_of(r)
            row[mode] = {'hyp': text, 'pieces': ps, 'finish_to_final': tf - r['finish'], 'duty': r['duty'],
                         'wall': tf - r['t0'], **meeting_scores(it, ps, text)}
        res['meetings'].append(row)
    srv.close()
    path = f'{args.out}/{args.name}.json'
    json.dump(res, open(path, 'w'), ensure_ascii=False, indent=1)
    print(path)


def ms(s):
    return f'{s * 1000:.0f} ms' if s < 1 else f'{s:.2f} s'


def report(paths):
    rs = [json.load(open(p)) for p in paths]
    r0 = rs[0]
    out = [f'Measured {r0["date"]} on {r0["chip"]}, macOS {r0["macos"]}. Error rates as Voxt scores them '
           '(characters for Chinese, words for English, fillers ignored).', '']
    out += ['Model load (`serve` start to `ready`): ' +
            ', '.join(f'{r["name"]} {r["load"]:.1f} s' for r in rs) + '.', '']

    out += ['## Clips, offline (file mode)', '']
    sets = list(dict.fromkeys(c['set'] for c in r0['clips']))
    out += ['| model | ' + ' | '.join(sets) + ' | all |', '|---' * (len(sets) + 2) + '|']
    for r in rs:
        cells = [f'{100 * rate([(c["ref"], c["hyp"]) for c in r["clips"] if c["set"] == s]):.1f}%' for s in sets]
        out.append(f'| {r["name"]} | ' + ' | '.join(cells) + f' | {100 * rate([(c["ref"], c["hyp"]) for c in r["clips"]]):.1f}% |')
    out += ['', 'Neural Engine time per clip, median: ' + ', '.join(
        f'{r["name"]} {ms(statistics.median(c["busy"] for c in r["clips"] if c["busy"] is not None))}' for r in rs) + '.', '']

    out += ['## Long clips: offline and live', '',
            'Live: the two long clips play at once, one stream each (as a meeting\'s two tracks), 100 ms at a time '
            'at real time. Piece lag is from the end of a sentence\'s audio to its piece; Finish to final is from '
            'the last audio to the final text.', '',
            '| model | clip | audio | offline | live | pieces | piece lag, median / max | Finish to final | duty |',
            '|---|---|---|---|---|---|---|---|---|']
    for r in rs:
        off = {x['id']: x for x in r['long_offline']}
        for x in r['long_live']:
            med, mx = lag_stats(x['pieces'])
            dur = x['dur']
            out.append(f'| {r["name"]} | {x["id"]} | {dur:.0f} s | {100 * rate([(x["ref"], off[x["id"]]["hyp"])]):.1f}% | '
                       f'{100 * rate([(x["ref"], x["hyp"])]):.1f}% | {len(x["pieces"])} | {ms(med)} / {ms(mx)} | '
                       f'{ms(x["finish_to_final"])} | {x["duty"].get("duty", "")} |')

    out += ['', '## Meetings: one stereo stream with speakers', '',
            f'Built from the clips: the remote voices (Serena, Uncle_Fu, Ryan, Aiden) on the system track, {ME} '
            f'(the local user) on the microphone, two remote turns then one of hers, {GAP} s apart. '
            f'"speakers" adds the speakers\' echo to the microphone ({ECHO_GAIN}, {ECHO_DELAY / 16:.0f} ms later). '
            'The final pass recognises each track on its own (file mode, as Voxt\'s final pass does), scored per track: '
            'her text against the microphone track, the remote text against the system track. With the speakers\' echo, '
            'the microphone track also holds the remote side, whose lines Voxt drops as echoes; this does not, so that row is left out. '
            'The stereo stream is sent at once (offline) or at real time (live). For the offline stream, the last column '
            'pair is the time from sending the audio to the final text. cpCER scores each speaker\'s text '
            'against the reference speaker it maps to. "Me" pieces: pieces marked as the local user that are hers; '
            'her turns found: her turns with at least one such piece.', '',
            '| model | meeting | mode | CER | cpCER | speakers (ref / found) | "me" pieces right | her turns found | piece lag, median / max | Finish to final | duty |',
            '|---|---|---|---|---|---|---|---|---|---|---|']
    for r in rs:
        for m in r['meetings']:
            if 'tracks' in m and m['id'] != 'meeting-speakers':  # its microphone track holds the echo, which Voxt drops
                t = m['tracks']
                out.append(f'| {r["name"]} | {m["id"].split("-", 1)[1]} ({m["dur"]:.0f} s) | final pass, per track | '
                           f'{100 * t["rate"]:.1f}% (mic {100 * t["mic_rate"]:.1f}%, system {100 * t["system_rate"]:.1f}%) | | | | | | | |')
            for mode in ('offline', 'live'):
                x = m[mode]
                med, mx = lag_stats(x['pieces'])
                lag = f'{ms(med)} / {ms(mx)}' if mode == 'live' else ''
                out.append(f'| {r["name"]} | {m["id"].split("-", 1)[1]} ({m["dur"]:.0f} s) | stream, {mode} | {100 * x["cer"]:.1f}% | '
                           f'{100 * x["cpcer"]:.1f}% | {x["ref_speakers"]} / {x["hyp_speakers"]} | '
                           f'{x["me_right"]}/{x["me_pieces"]} | {x["me_found"]}/{x["me_turns"]} | {lag} | '
                           f'{ms(x["finish_to_final"])} | {x["duty"].get("duty", "")} |')
    print('\n'.join(out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    for k in ('voxt', 'bin', 'model', 'silero', 'diar', 'name'):
        r.add_argument('--' + k, required=True)
    r.add_argument('--out', default='out')
    p = sub.add_parser('report')
    p.add_argument('runs', nargs='+')
    a = ap.parse_args()
    run(a) if a.cmd == 'run' else report(a.runs)


if __name__ == '__main__':
    main()
