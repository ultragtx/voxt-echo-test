#!/bin/sh
# Real recordings, 10 minutes each (longform.py): Nano, 2B and Qwen3-ASR, offline and live at real time,
# then the report in results/<date>-longform.md. About an hour, most of it the live runs.
#   VOXT, DIAR, MODELS  as run.sh
#   OMNI   Voxt's omni runtime for Qwen (default: the installed Voxt's)
#   GO     the go binary (default: go on PATH)
#   ONLY   "nano", "2b" or "qwen" to run one system
#   SKIP_LIVE=1  only the per-sentence timings (after a full run)
set -eu
cd "$(dirname "$0")"
VOXT=$(cd "${VOXT:-../../sglang-omni/Voxt}" && pwd)
DIAR=${DIAR:-../../cohere-transcribe-coreml-ane/build_diar}
MODELS=${MODELS:-"$HOME/Library/Application Support/SGLang Omni/models"}
OMNI=${OMNI:-/Applications/Voxt.app/Contents/Resources/omni}
GO=${GO:-go}
BIN="$VOXT/helper/.build/release/voxtnew-ane"
snap() { ls -d "$MODELS/models--$1/snapshots/"*/ | head -1; }
py() { uv run --no-project --with numpy --with huggingface_hub python -I "$@"; }
want() { [ -z "${ONLY:-}" ] || [ "$ONLY" = "$1" ]; }
[ -f out/longform/items.json ] || py longform.py prep
(cd "$VOXT/helper" && swift build -c release --product voxtnew-ane >/dev/null)
SILERO=$(snap mlx-community--silero-vad-v6)
[ -z "${SKIP_LIVE:-}" ] && want nano && py longform.py ane --bin "$BIN" --model "$(snap ultragtx--cohere-transcribe-2.0-nano-coreml-int8)" --silero "$SILERO" --diar "$DIAR" --name nano
[ -z "${SKIP_LIVE:-}" ] && want 2b && py longform.py ane --bin "$BIN" --model "$(snap ultragtx--cohere-transcribe-2.0-coreml-int8)" --silero "$SILERO" --diar "$DIAR" --name 2b
[ -f out/longform/segs.jsonl ] || py longform.py segments
for m in nano 2b; do
	want $m || continue
	case $m in
	nano) dir=$(snap ultragtx--cohere-transcribe-2.0-nano-coreml-int8) ;;
	2b) dir=$(snap ultragtx--cohere-transcribe-2.0-coreml-int8) ;;
	esac
	py longform.py ane-segs --bin "$BIN" --model "$dir" --silero "$SILERO" --name $m
done
if want qwen; then
	t="$VOXT/app/zz_longform_qwen_test.go"
	cp qwen_longform_test.go "$t"
	trap 'rm -f "$t"' EXIT
	here=$(pwd)
	tests='^TestLongformQwen(Segments)?$'
	[ -n "${SKIP_LIVE:-}" ] && tests='^TestLongformQwenSegments$'
	(cd "$VOXT" && VOXTNEW_EVAL=1 VOXTNEW_OMNI_RUNTIME="$OMNI" LONGFORM_ITEMS="$here/out/longform/items.json" \
		LONGFORM_OUT="$here/out/longform/qwen.json" \
		LONGFORM_SEGS="$here/out/longform/segs.jsonl" LONGFORM_SEGS_OUT="$here/out/longform/segs-qwen.json" \
		"$GO" test -count=1 -timeout 2h -run "$tests" -v ./app | grep -E '^(---|ok|FAIL)|offline in|live:')
	rm -f "$t"
fi
mkdir -p results
py longform.py report >"results/$(date +%Y-%m-%d)-longform.md"
echo "results/$(date +%Y-%m-%d)-longform.md"
