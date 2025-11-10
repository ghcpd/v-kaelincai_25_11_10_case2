#!/usr/bin/env bash
set -e
echo Server started with PID $PID
pytest -q tests
