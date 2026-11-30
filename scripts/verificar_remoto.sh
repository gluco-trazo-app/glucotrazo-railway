#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
if command -v python3 >/dev/null 2>&1 && python3 -c 'import zoneinfo' >/dev/null 2>&1; then
  PYTHON=python3
elif command -v python >/dev/null 2>&1 && python -c 'import zoneinfo' >/dev/null 2>&1; then
  PYTHON=python
else
  echo 'Se requiere Python 3.11+.' >&2; exit 1
fi
if (( $# != 0 )); then
  echo 'Usa variables de entorno; no pases credenciales como argumentos.' >&2; exit 1
fi
exec "$PYTHON" "$ROOT/scripts/verificar_remoto.py"
