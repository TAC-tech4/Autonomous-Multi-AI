#!/usr/bin/env bash
set -eu
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m playwright install --with-deps chromium --only-shell
