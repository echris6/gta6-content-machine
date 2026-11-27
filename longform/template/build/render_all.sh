#!/bin/bash
# Render chapters (two at a time) from their own projects into renders/chNN.mp4. usage: build/render_all.sh ch01 ch02 ...
cd "$(dirname "$0")/.."; mkdir -p renders/logs; export HYPERFRAMES_RENDER_LOCK=off
run() { ( cd build/proj/$1 && npx --yes hyperframes@0.9.72 render . -q looks --workers 4 --no-wait -o ../../../renders/$1.mp4 > ../../../renders/logs/$1.log 2>&1 ); echo "$1 done $(date +%H:%M:%S)"; }
export -f run
printf "%s\n" "$@" | xargs -P 2 -I{} bash -c 'run {}'
echo ALL_DONE
