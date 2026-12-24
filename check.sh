#!/usr/bin/env bash
set -euo pipefail
python3 -m unittest -v
python3 release.py --help
