#!/bin/sh
# Round-trips every WAV in $1 through M4A (AAC) as Voxt keeps meeting recordings, into $2.
set -eu
src=$1 dst=$2
mkdir -p "$dst/m4a" "$dst/wav"
for f in "$src"/*.wav; do
	b=$(basename "$f" .wav)
	/usr/bin/afconvert -f m4af -d aac -s 1 "$f" "$dst/m4a/$b.m4a"
	/usr/bin/afconvert -f WAVE -d LEI16@16000 -c 1 "$dst/m4a/$b.m4a" "$dst/wav/$b.wav"
done
