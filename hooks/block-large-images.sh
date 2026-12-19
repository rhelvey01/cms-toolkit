#!/usr/bin/env sh
# Launcher for block_large_images.py (PreToolUse hook on Read).
# Fast path: if the Read is not for an image file, exit at once without
# starting Python. Otherwise run the check with whichever Python is installed
# (python3, python or py; skips the Windows Store "python" stub).
# Fails open: no Python, or any launcher problem, lets the Read go through.

input=$(cat)

lower=$(printf '%s' "$input" | tr '[:upper:]' '[:lower:]')
case "$lower" in
  *.jpg\"*|*.jpeg\"*|*.png\"*|*.webp\"*|*.gif\"*|*.bmp\"*|*.tif\"*|*.tiff\"*) ;;
  *) exit 0 ;;
esac

script="$(dirname "$0")/block_large_images.py"
for p in python3 python py; do
  bin=$(command -v "$p" 2>/dev/null) || continue
  case "$bin" in *WindowsApps*) continue ;; esac
  printf '%s' "$input" | "$bin" "$script"
  exit $?
done
exit 0
