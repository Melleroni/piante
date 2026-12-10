#!/bin/bash
# Alza di uno la versione in sw.js, index.html e versione.txt (es. piante-v26 -> piante-v27).
# Uso, dalla cartella del progetto:  bash strumenti/nuova-versione.sh
cd "$(dirname "$0")/.." || exit 1
old=$(cat versione.txt); n=${old#piante-v}; new="piante-v$((n+1))"
sed -i '' "s/'$old'/'$new'/" sw.js
sed -i '' "s/<meta name=\"versione\" content=\"$old\">/<meta name=\"versione\" content=\"$new\">/" index.html
echo "$new" > versione.txt
echo "Versione: $new"
python3 strumenti/controlla.py
