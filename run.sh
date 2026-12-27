#!/bin/sh
# mac / linux：sh run.sh test | render 4k | render 1080 | join 1080
cd "$(dirname "$0")" || exit 1
B="${BLENDER:-$(command -v blender || echo /Applications/Blender.app/Contents/MacOS/Blender)}"
[ -f data/hubei.blend ] || "$B" -b --factory-startup -P data/whole.py
[ -f data/hubei.blend ] || exit 1
exec "$B" -b data/hubei.blend -P data/render.py -- "$@"
