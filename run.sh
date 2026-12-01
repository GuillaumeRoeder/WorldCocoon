#!/bin/sh
set -e
cd "$(dirname "$0")"

pick_python() {
    for candidate in python3.15 python3.14 python3.13 python3.12 python3.11 python3.10 python3; do
        if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
            echo "$candidate"
            return 0
        fi
    done
    return 1
}

if ! PY=$(pick_python); then
    echo "[ERREUR] Python 3.10+ requis. Installez python3.11+ (https://www.python.org/downloads/) puis relancez ./run.sh"
    exit 1
fi
echo "[OK] Utilisation de $PY"

if [ -d .venv ]; then
    .venv/bin/python -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null || rm -rf .venv
fi
if [ ! -d .venv ]; then
    "$PY" -m venv .venv
fi

. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m cocoon
