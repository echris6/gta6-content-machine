#!/bin/bash
# stage.sh EDIT_ID NN: build shortform/edits/EDIT_ID/plan.json with the evidence pack, stage rounds/rNN, and log timings.
# usage (from anywhere): shortform/stage.sh kai-spoke-too-soon 1
set -e
cd "$(dirname "$0")/.."            # the repo root
PY=${PYTHON:-python3}
ID=$1; NN=$2; D=shortform/edits/$ID; LOG=$D/timing.log
[ -n "$ID" ] && [ -n "$NN" ] || { echo "usage: shortform/stage.sh EDIT_ID ROUND_NUMBER"; exit 2; }
FREE=$(df -Pk . | awk 'NR==2{print int($4/1048576)}'); [ "$FREE" -ge 8 ] || { echo "only ${FREE} GB free: renders need ~6 GB of temp frames; free some space first"; exit 1; }
t0=$(date +%s); rm -rf "$D/se/evidence"   # no stale files from a longer earlier round
$PY shortform/build.py $D/plan.json --evidence $D/se/evidence > $D/se_build_r$NN.log 2>&1 || { echo "BUILD FAILED"; tail -25 $D/se_build_r$NN.log; exit 1; }
t1=$(date +%s)
R=$($PY shortform/round.py $D/plan.json $NN)
echo "$(date +%H:%M:%S) r$NN build+evidence $((t1 - t0))s" >> $LOG
tail -3 $D/se_build_r$NN.log; head -30 "$R/rule-check.md"; echo "staged $R"
