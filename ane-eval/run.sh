#!/bin/sh
# Runs ane_eval.py on Nano and 2B, then writes the report to results/<date>.md.
#   VOXT    the Voxt checkout (its testdata/eval and helper/.build/release/voxtnew-ane)
#   DIAR    Nemotron 3's Core ML step (diar/export_nemotron3.py in cohere-transcribe-coreml-ane)
#   MODELS  Voxt's model library; Nano, 2B and Silero as Voxt downloads them
#   ONLY    "nano" or "2b" to run one model
set -eu
cd "$(dirname "$0")"
VOXT=${VOXT:-../../sglang-omni/Voxt}
DIAR=${DIAR:-../../cohere-transcribe-coreml-ane/build_diar}
MODELS=${MODELS:-"$HOME/Library/Application Support/SGLang Omni/models"}
BIN="$VOXT/helper/.build/release/voxtnew-ane"
snap() { ls -d "$MODELS/models--$1/snapshots/"*/ | head -1; }
SILERO=$(snap mlx-community--silero-vad-v6)
(cd "$VOXT/helper" && swift build -c release --product voxtnew-ane >/dev/null)
py() { uv run --no-project --with numpy python -I "$@"; }
for m in nano 2b; do
	[ -n "${ONLY:-}" ] && [ "$ONLY" != "$m" ] && continue
	case $m in
	nano) dir=$(snap ultragtx--cohere-transcribe-2.0-nano-coreml-int8) ;;
	2b) dir=$(snap ultragtx--cohere-transcribe-2.0-coreml-int8) ;;
	esac
	py ane_eval.py run --voxt "$VOXT" --bin "$BIN" --model "$dir" --silero "$SILERO" --diar "$DIAR" --name "$m" --out out
done
mkdir -p results
py ane_eval.py report $(ls out/nano.json out/2b.json 2>/dev/null) >"results/$(date +%Y-%m-%d).md"
echo "results/$(date +%Y-%m-%d).md"
