#!/bin/bash
set -e

VENV_DIR="/tmp/vercel-build-venv"
if command -v uv >/dev/null 2>&1; then
  uv venv --python "$(command -v python3)" "$VENV_DIR"
  uv pip install --python "$VENV_DIR/bin/python" -r requirements.txt
else
  python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install -r requirements.txt
fi

"$VENV_DIR/bin/python" manage.py collectstatic --noinput --clear

rm -rf staticfiles_build
mkdir -p staticfiles_build/static
cp -r staticfiles/. staticfiles_build/static/
