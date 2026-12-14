#!/bin/sh
# Power of a whole Voxt meeting in the app (app_power.py): Voxt Echo records a meeting while the AISHELL-4 clip plays
# through the speakers, once per mode you set up when asked. About 15 minutes with your hands on Voxt Echo between modes.
#   MODES  which to run, default idle,qwen,2b,nano
set -eu
cd "$(dirname "$0")"
py() { uv run -q --no-project --with numpy --with huggingface_hub python -I "$@"; }
sudo /usr/bin/powermetrics -n 1 -i 100 --samplers cpu_power >/dev/null  # asks for the password once
[ -f out/longform/items.json ] || py longform.py prep
mkdir -p out/app-power
py app_power.py run --modes "${MODES:-idle,qwen,2b,nano}" | tee out/app-power/report.md
