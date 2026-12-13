#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
"${PYTHON:-python}" -m unittest discover -s tests/vr -v
echo "VR PASS"
