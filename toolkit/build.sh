#!/bin/bash
# usage: build.sh spec.json final_name.mp4   (run from the folder holding make_short.py + music_gen.py)
set -e
SPEC=$1; NAME=$2
OUT=$(python3 -c "import json;print(json.load(open('$SPEC')).get('out_dir','.'))")
python3 make_short.py "$SPEC" full
python3 make_short.py "$SPEC" thumb
python3 music_gen.py "$OUT/timing.json" "$OUT/music.wav"
D=$(python3 -c "import json;print(json.load(open('$OUT/timing.json'))['duration'])")
ffmpeg -y -loglevel error -f concat -safe 0 -i "$OUT/list.txt" -c copy "$OUT/_v.mp4"
ffmpeg -y -loglevel error -i "$OUT/_v.mp4" -i "$OUT/music.wav" -map 0:v -map 1:a -c:v copy -af "volume=-4dB" -c:a aac -b:a 192k -t "$D" "$OUT/$NAME"
rm -f "$OUT"/s*.mp4 "$OUT/_v.mp4"
echo "done $OUT/$NAME"
