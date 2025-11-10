#!/usr/bin/env bash
python -m venv .venv; 
# Windows friendly activation not included; run .venv\\Scripts\\activate or source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
