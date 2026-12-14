#!/bin/sh
# Power of live meeting recognition on Nano, 2B and Qwen3-ASR (power.py), about 12 minutes.
# Asks for the sudo password once (powermetrics). Quit Voxt and Voxt Echo first and leave the Mac alone.
#   VOXT, DIAR, MODELS, OMNI, GO  as longform.sh
set -eu
cd "$(dirname "$0")"
VOXT=$(cd "${VOXT:-../../sglang-omni/Voxt}" && pwd)
DIAR=$(cd "${DIAR:-../../cohere-transcribe-coreml-ane/build_diar}" && pwd)
MODELS=${MODELS:-"$HOME/Library/Application Support/SGLang Omni/models"}
OMNI=${OMNI:-/Applications/Voxt.app/Contents/Resources/omni}
GO=${GO:-go}
snap() { ls -d "$MODELS/models--$1/snapshots/"*/ | head -1; }
py() { uv run -q --no-project --with numpy --with huggingface_hub python -I "$@"; }
sudo /usr/bin/powermetrics -n 1 -i 100 --samplers cpu_power >/dev/null  # asks for the password once
mkdir -p out/power
[ -f out/longform/items.json ] || py longform.py prep
(cd "$VOXT/helper" && swift build -c release --product voxtnew-ane >/dev/null)
py power.py run --voxt "$VOXT" --bin "$VOXT/helper/.build/release/voxtnew-ane" \
	--nano "$(snap ultragtx--cohere-transcribe-2.0-nano-coreml-int8)" --b2 "$(snap ultragtx--cohere-transcribe-2.0-coreml-int8)" \
	--silero "$(snap mlx-community--silero-vad-v6)" --diar "$DIAR" --omni "$OMNI" --go "$GO" | tee out/power/report.md
