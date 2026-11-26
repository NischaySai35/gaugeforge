#!/bin/sh
# check  : run the test suite, re-verify the committed benchmark, then the key-free demo
# studio : launch GaugeForge Studio on port 8501
# anything else is passed to the gaugeforge CLI, e.g. `generate --n 50`
set -e
case "$1" in
  check)
    python -m pytest -q
    for d in examples/tasks benchmark/data; do
      [ -f "$d/manifest.json" ] && gaugeforge validate "$d"
    done
    gaugeforge demo --out /tmp/gaugeforge-demo
    ;;
  studio)
    exec streamlit run app/dashboard.py --server.address=0.0.0.0 --server.port=8501 --server.headless=true
    ;;
  *)
    exec gaugeforge "$@"
    ;;
esac
