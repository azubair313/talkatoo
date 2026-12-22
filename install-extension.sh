#!/bin/bash
set -e
EXT_DIR="$HOME/.local/share/gnome-shell/extensions/talkatoo@zubair"
mkdir -p "$EXT_DIR"
cp talkatoo/extension/metadata.json "$EXT_DIR/"
cp talkatoo/extension/extension.js "$EXT_DIR/"
echo "Installed to $EXT_DIR"
echo "Now restart GNOME Shell (Alt+F2 → 'r') or log out/in."
echo "Then enable: gnome-extensions enable talkatoo@zubair"
