#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 -m venv .venv
.venv/bin/python -m pip install -r map-production/requirements.txt
export HGT="${HGT:-$PWD/map-production/N52E021.hgt.gz}"
if [ ! -f "$HGT" ]; then
 curl -fL 'https://s3.amazonaws.com/elevation-tiles-prod/skadi/N52/N52E021.hgt.gz' -o "$HGT.part"
 gzip -t "$HGT.part"
 mv "$HGT.part" "$HGT"
fi
.venv/bin/python map-production/gis/trace.py
.venv/bin/python map-production/gis/region.py
QT_QPA_PLATFORM=offscreen /usr/bin/python3 map-production/gis/region_project.py
.venv/bin/python map-production/living/run.py "$@"
