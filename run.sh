#!/bin/bash
set -e

echo "=== install ffmpeg ==="
sudo apt-get update -qq
sudo apt-get install -y -qq ffmpeg fonts-dejavu-core

echo "=== install python packages ==="
python3 -m pip install -q -r requirements.txt

echo "=== credentials ==="
python3 load_creds.py

echo "=== make video ==="
python3 main.py --count 1

echo "=== weekly stats (Mondays) ==="
if [ "$(date -u +%u)" = "1" ]; then
  python3 stats.py || true
fi

echo "=== save state ==="
git config user.name "shorts-factory"
git config user.email "shorts-factory@users.noreply.github.com"
git add state.json || true
if ! git diff --cached --quiet; then
  git commit -m "state: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  git push
fi
