#!/bin/bash
rm -rf "$HOME/.local/share/explorador-dual" "$HOME/.local/bin/explorador-dual" "$HOME/.local/share/explorador-forense" "$HOME/.local/bin/explorador-forense" \
       "$HOME/.local/share/applications/explorador-forense.desktop" "$HOME/.local/share/applications/mx.hectorfe.ExploradorForense.desktop" \
       "$HOME/.local/share/metainfo/mx.hectorfe.ExploradorForense.metainfo.xml" \
       "$HOME/.local/share/icons/hicolor/scalable/apps/explorador-forense.svg"
echo "Explorador Forense desinstalado (su configuración queda en ~/.config/HectorFuentes)."
