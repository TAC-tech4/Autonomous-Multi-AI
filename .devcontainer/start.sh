#!/usr/bin/env bash
set -eu
mkdir -p .data
nohup .venv/bin/python -m amai.server > .data/server.log 2>&1 </dev/null &
