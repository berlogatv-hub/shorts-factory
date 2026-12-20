#!/bin/bash
cd "$(dirname "$0")"
python3 -m pip install -r requirements.txt || python3 -m pip install --break-system-packages -r requirements.txt
echo
echo DONE. Now double-click 2-AUTH-MAC.command
read -n 1 -s -r -p "Press any key to close..."
