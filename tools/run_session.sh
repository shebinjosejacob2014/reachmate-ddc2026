#!/bin/bash
# Live session view: full log to a file, key lines on screen. The camera preview (live screen) runs whenever no
# session does: stopped here before the session takes the camera, restarted when it ends.
cd ~/reach_coach
touch STOP_PREVIEW; sleep 3
L=logs/sessions/live_$(date +%H%M%S).log
mkdir -p logs/sessions
.venv/bin/python -u tools/p7_rehab_session.py "$@" 2>&1 | tee $L | sed -u -E "s/\x1b\[[0-9;]*m//g; s/^[0-9-]+ ([0-9:]+)\.[0-9]+ \| [A-Z]+ +\| /\1  /" | grep --line-buffered -E ">>>|rep [0-9]|TOUCH|touch|initialiser|measured|target |STOP|stop|fault|rejected|refusing|waiting|session|calibration|backing|saved|rror|PREVIEW|target|agent|3D search|level|EVENT|REPORT|staging|seat"
echo; echo "=== finished. full log: $L"
rm -f STOP_PREVIEW
(setsid nohup .venv/bin/python tools/live_preview.py > logs/live_preview.log 2>&1 < /dev/null &)
