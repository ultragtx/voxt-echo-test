"""Power of a whole Voxt meeting, in the app: the first 150 s of longform.py's AISHELL-4 meeting play through
the Mac's speakers (the system track hears it, the microphone hears its echo) while Voxt Echo records a meeting,
once in each mode you set up when asked. powermetrics samples the whole Mac every 0.5 s; each mode's power is the
average over seconds 25-145 of the playback. The processes that do the work are sampled too (ps), so the
report shows what ran on the GPU in each mode. Writes out/app-power/ and prints a Markdown table.

Run app_power.sh: it asks for the sudo password once (powermetrics), then walks you through the modes.
"""
import argparse
import json
import os
import subprocess
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ane_eval  # noqa: E402
import power  # noqa: E402

OUT = 'out/app-power'
SECONDS, SKIP, WINDOW = 150, 25, 120
WORKERS = ('Voxt Echo', 'voxtnew-helper', 'voxtnew-ane', 'qwen3_asr_server', 'silero_vad_server',
           'moss_transcribe_diarize_server', 'llama-server', 'mlx_lm', 'llm_server')
MODES = [
    ('idle', 'Voxt Echo open, no meeting', 'Open Voxt Echo and leave it without a meeting.'),
    ('qwen', 'Qwen3-ASR meeting (power-saving off)',
     'Settings → Experimental: turn Power-saving meeting mode OFF. Start a meeting (Meeting mode, both tracks).'),
    ('2b', 'Power-saving meeting, 2B',
     'End the meeting. Turn Power-saving meeting mode ON with 2B. Start a new meeting.'),
    ('nano', 'Power-saving meeting, Nano',
     'End the meeting. Turn the switch off, choose Nano, wait for it to be ready, turn it on. Start a new meeting.'),
]


def ps_sample(stop, rows):
    """Every 2 s: CPU % and RSS of the processes that do the work, by name."""
    while not stop.wait(2):
        out = subprocess.run(['ps', '-axo', 'pcpu=,rss=,comm='], capture_output=True, text=True).stdout
        now, seen = time.time(), {}
        for line in out.splitlines():
            parts = line.split(None, 2)
            if len(parts) < 3:
                continue
            name = os.path.basename(parts[2].strip())
            if any(name.startswith(w) for w in WORKERS):
                c, m = seen.get(name, (0.0, 0))
                seen[name] = (c + float(parts[0]), m + int(parts[1]))
        rows.append((now, seen))


def procs(rows, a, b):
    xs = [s for t, s in rows if a <= t <= b]
    names = sorted({n for s in xs for n in s})
    return {n: round(float(np.mean([s.get(n, (0, 0))[0] for s in xs])), 1) for n in names}


def run(args):
    os.makedirs(OUT, exist_ok=True)
    item = json.load(open('out/longform/items.json'))[0]
    clip = os.path.abspath(f'{OUT}/clip.wav')
    ane_eval.write_wav(clip, ane_eval.read_wav(item['wav'])[: SECONDS * ane_eval.SR])
    modes = [m for m in MODES if m[0] in args.modes.split(',')]
    raw = f'{OUT}/powermetrics.txt'
    pm = subprocess.Popen(['sudo', '-n', '/usr/bin/powermetrics', '--samplers', 'cpu_power,gpu_power,ane_power', '-i', '500'],
                          stdout=subprocess.PIPE)
    sink = open(raw, 'wb')

    def copy():
        try:
            import shutil
            shutil.copyfileobj(pm.stdout, sink)
        except ValueError:
            pass
    threading.Thread(target=copy, daemon=True).start()
    stop, rows = threading.Event(), []
    threading.Thread(target=ps_sample, args=(stop, rows), daemon=True).start()
    windows = {}
    try:
        for key, label, how in modes:
            input(f'\n[{label}]\n  {how}\n  Then press Enter, keep your hands off the Mac and stay quiet for {SECONDS + 10} s. ')
            time.sleep(5)
            start = time.time()
            if key == 'idle':
                time.sleep(SECONDS)
            else:
                subprocess.run(['afplay', clip], check=True)
            windows[key] = (start + SKIP, start + SKIP + WINDOW)
            print(f'  done: {label}', flush=True)
        print('\nYou can end the meeting now.')
    finally:
        time.sleep(1)
        stop.set()
        pm.stdout.close()
        try:
            pm.wait(10)
        except subprocess.TimeoutExpired:
            pass
        sink.close()
    ss = power.samples(raw)
    res = {k: power.average(ss, a, b) | {'procs': procs(rows, a, b)} for k, (a, b) in windows.items()}
    res['chip'] = ane_eval.chip()
    res['date'] = time.strftime('%Y-%m-%d %H:%M')
    json.dump(res, open(f'{OUT}/app-power.json', 'w'), indent=1)
    report()


def report():
    res = json.load(open(f'{OUT}/app-power.json'))
    out = [f'Measured {res["date"]} on {res["chip"]}: Voxt Echo recording a meeting while the first {SECONDS} s of the '
           f'AISHELL-4 meeting play through the speakers, average over seconds {SKIP}-{SKIP + WINDOW} (powermetrics, whole Mac).', '',
           '| mode | whole Mac | CPU | GPU | ANE | busiest processes (CPU %) |', '|---|---|---|---|---|---|']
    for key, label, _ in MODES:
        if key not in res:
            continue
        r = res[key]
        top = ', '.join(f'{n} {c:.0f}%' for n, c in sorted(r['procs'].items(), key=lambda x: -x[1]) if c >= 1)
        out.append(f'| {label} | {r["combined"]:.2f} W | {r["cpu"]:.2f} W | {r["gpu"]:.2f} W | {r["ane"]:.2f} W | {top} |')
    print('\n'.join(out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--modes', default='idle,qwen,2b,nano')
    sub.add_parser('report')
    a = ap.parse_args()
    run(a) if a.cmd == 'run' else report()


if __name__ == '__main__':
    main()
