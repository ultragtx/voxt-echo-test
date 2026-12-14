"""Power of live meeting recognition: the first 150 s of longform.py's AISHELL-4 meeting played at real time
on Nano and 2B (voxtnew-ane's merged stereo stream, Silero and Nemotron 3) and on Qwen3-ASR (Voxt's GPU
meeting track, qwen_longform_test.go), with powermetrics sampling the whole Mac every 0.5 s. Each system's
power is the average over its seconds 25-145 (after the model loads and the stream settles). The baseline
is the Mac idle, before and after. Writes out/power/power.json and prints a Markdown table.

Needs `sudo powermetrics`: run power.sh, which asks for the password once, or allow powermetrics without a
password (README). Quit Voxt and Voxt Echo first, and leave the Mac alone while it runs (about 12 minutes).
"""
import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ane_eval  # noqa: E402

OUT = 'out/power'
SECONDS, SKIP, WINDOW = 150, 25, 120
IDLE = 60
LABEL = {'idle': 'Mac idle', 'nano': 'Cohere Nano, Neural Engine', '2b': 'Cohere 2B, Neural Engine',
         'qwen': 'Qwen3-ASR 1.7B, GPU'}


def samples(path):
    """(unix time at the sample's end, {cpu, gpu, ane, combined} in W) per powermetrics sample."""
    out, cur, at = [], {}, None
    head = re.compile(r'\*\*\* Sampled system activity \((.+?)\) \(([\d.]+)ms elapsed\)')
    for line in open(path, errors='replace'):
        m = head.match(line)
        if m:
            if at is not None and 'combined' in cur:
                out.append((at, cur))
            at = datetime.datetime.strptime(m.group(1), '%a %b %d %H:%M:%S %Y %z').timestamp()
            cur = {}
            continue
        for key, name in (('CPU Power:', 'cpu'), ('GPU Power:', 'gpu'), ('ANE Power:', 'ane'), ('Combined Power', 'combined')):
            if line.startswith(key):
                cur[name] = float(line.split(':')[-1].split()[0]) / 1000
    if at is not None and 'combined' in cur:
        out.append((at, cur))
    return out


def average(ss, a, b):
    xs = [v for t, v in ss if a <= t <= b]
    return {k: float(np.mean([x[k] for x in xs])) for k in ('cpu', 'gpu', 'ane', 'combined')} | {'n': len(xs)}


def ane_live(args, model, name):
    item = json.load(open('out/longform/items.json'))[0]
    x = ane_eval.read_wav(item['wav'])[: SECONDS * ane_eval.SR]
    wav = os.path.abspath(f'{OUT}/live-stereo.wav')
    ane_eval.write_wav(wav, np.stack([np.zeros_like(x), x], 1).reshape(-1), channels=2)
    a = argparse.Namespace(bin=args.bin, model=model, silero=args.silero, diar=args.diar)
    srv = ane_eval.Serve(a)
    start = time.time()
    r = ane_eval.play(srv, [{'wav': wav, 'lang': item['lang']}], 1, stereo=True, realtime=True)[0]
    srv.close()
    print(f'{name}: {len(ane_eval.pieces_of(r))} pieces', flush=True)
    return start


def qwen_live(args, test_bin):
    out = os.path.abspath(f'{OUT}/qwen-live.json')
    env = dict(os.environ, VOXTNEW_EVAL='1', VOXTNEW_OMNI_RUNTIME=args.omni, LONGFORM_MODE='live',
               LONGFORM_SECONDS=str(SECONDS), LONGFORM_ITEMS=os.path.abspath('out/longform/items.json'), LONGFORM_OUT=out)
    subprocess.run([test_bin, '-test.run', '^TestLongformQwen$', '-test.v', '-test.timeout', '30m'],
                   cwd=f'{args.voxt}/app', env=env, check=True, stdout=subprocess.DEVNULL)
    live = json.load(open(out))['items'][0]['live']
    print(f'qwen: {len(live["lines"])} lines', flush=True)
    return live['start']


def build_qwen(args):
    t = f'{args.voxt}/app/zz_longform_qwen_test.go'
    shutil.copy('qwen_longform_test.go', t)
    try:
        test_bin = os.path.abspath(f'{OUT}/qwen.test')
        subprocess.run([args.go, 'test', '-c', '-o', test_bin, './app'], cwd=args.voxt, check=True)
    finally:
        os.remove(t)
    return test_bin


def run(args):
    if subprocess.run(['pgrep', '-x', 'Voxt'], capture_output=True).returncode == 0 or \
            subprocess.run(['pgrep', '-x', 'Voxt Echo'], capture_output=True).returncode == 0:
        raise SystemExit('Quit Voxt and Voxt Echo first: they would add their own power.')
    if subprocess.run(['sudo', '-n', '/usr/bin/powermetrics', '-n', '1', '-i', '100', '--samplers', 'cpu_power'],
                      capture_output=True).returncode != 0:
        raise SystemExit('powermetrics needs sudo: run power.sh, or allow it without a password (README).')
    os.makedirs(OUT, exist_ok=True)
    test_bin = build_qwen(args)  # before measuring: a build would use the CPU
    raw = f'{OUT}/powermetrics.txt'
    # powermetrics writes to our pipe; closing the pipe ends it (SIGPIPE), so it needs no sudo kill.
    pm = subprocess.Popen(['sudo', '-n', '/usr/bin/powermetrics', '--samplers', 'cpu_power,gpu_power,ane_power', '-i', '500'],
                          stdout=subprocess.PIPE)
    sink = open(raw, 'wb')
    def copy():
        try:
            shutil.copyfileobj(pm.stdout, sink)
        except ValueError:
            pass  # the pipe was closed to end powermetrics
    copier = threading.Thread(target=copy, daemon=True)
    copier.start()
    windows = {}
    try:
        time.sleep(5)
        print('idle', flush=True)
        t = time.time()
        time.sleep(IDLE)
        windows['idle-before'] = (t + 5, t + IDLE)
        for name, model in (('nano', args.nano), ('2b', args.b2)):
            time.sleep(20)
            start = ane_live(args, model, name)
            windows[name] = (start + SKIP, start + SKIP + WINDOW)
        time.sleep(20)
        start = qwen_live(args, test_bin)
        windows['qwen'] = (start + SKIP, start + SKIP + WINDOW)
        time.sleep(30)  # Qwen's server stops after the test
        print('idle', flush=True)
        t = time.time()
        time.sleep(IDLE)
        windows['idle-after'] = (t + 5, t + IDLE)
    finally:
        time.sleep(1)
        pm.stdout.close()
        try:
            pm.wait(10)
        except subprocess.TimeoutExpired:
            print('powermetrics did not exit; it stops at its next sample', file=sys.stderr)
        sink.close()
    ss = samples(raw)
    res = {k: average(ss, a, b) for k, (a, b) in windows.items()}
    res['idle'] = {k: (res['idle-before'][k] + res['idle-after'][k]) / 2 for k in ('cpu', 'gpu', 'ane', 'combined')}
    res['chip'] = ane_eval.chip()
    res['date'] = time.strftime('%Y-%m-%d %H:%M')
    json.dump(res, open(f'{OUT}/power.json', 'w'), indent=1)
    report()


def report():
    res = json.load(open(f'{OUT}/power.json'))
    idle = res['idle']['combined']
    out = [f'Measured {res["date"]} on {res["chip"]}: the first {SECONDS} s of the AISHELL-4 meeting at real time, '
           f'average over seconds {SKIP}-{SKIP + WINDOW}, whole Mac (powermetrics). Idle is the average of '
           f'{res["idle-before"]["combined"]:.2f} W before and {res["idle-after"]["combined"]:.2f} W after.', '',
           '| system | whole Mac | above idle | CPU | GPU | ANE | a 1-hour meeting above idle |',
           '|---|---|---|---|---|---|---|']
    for k in ('idle', 'nano', '2b', 'qwen'):
        r = res[k]
        extra = r['combined'] - idle
        hour = f'{extra:.1f} Wh' if k != 'idle' else ''
        above = f'{extra:+.2f} W' if k != 'idle' else ''
        out.append(f'| {LABEL[k]} | {r["combined"]:.2f} W | {above} | {r["cpu"]:.2f} W | {r["gpu"]:.2f} W | {r["ane"]:.2f} W | {hour} |')
    print('\n'.join(out))


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    for k in ('voxt', 'bin', 'nano', 'b2', 'silero', 'diar', 'omni', 'go'):
        r.add_argument('--' + k, required=True)
    sub.add_parser('report')
    args = ap.parse_args()
    run(args) if args.cmd == 'run' else report()


if __name__ == '__main__':
    main()
