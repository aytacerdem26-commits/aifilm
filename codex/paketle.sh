#!/bin/bash
# Codex uzmanlık paketini üretir: bash codex/paketle.sh <çıktı klasörü>
set -e; r="$(cd "$(dirname "$0")/.." && pwd)"; o="${1:?çıktı klasörü}/higgsfield-yontemi"
mkdir -p "$o/scripts"; cp "$r/codex/higgsfield-yontemi/SKILL.md" "$o/"
cp "$r/scripts/cekim.py" "$r/scripts/sinema.json" "$o/scripts/"; cp "$r/templates/03_cekim_listesi.json" "$o/scripts/ornek_plan.json"
echo "$o"
