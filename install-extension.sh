#!/bin/bash
set -e
EXT_DIR="$HOME/.local/share/gnome-shell/extensions/talkatoo@zubair"
mkdir -p "$EXT_DIR"
cp talkatoo/extension/metadata.json "$EXT_DIR/"
cp talkatoo/extension/extension.js "$EXT_DIR/"
echo "Installed to $EXT_DIR"
echo "Now log out and back in (Wayland cannot restart GNOME Shell in place)."
echo "Then enable: gnome-extensions enable talkatoo@zubair"
