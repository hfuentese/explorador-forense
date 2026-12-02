#!/bin/bash
# Quita HF File Explorer instalado con instalar.sh (y nombres anteriores)
rm -rf "$HOME/.local/share/hf-file-explorer" "$HOME/.local/share/explorador-forense" "$HOME/.local/share/explorador-dual"
rm -f "$HOME/.local/bin/hf-file-explorer" "$HOME/.local/bin/explorador-forense" "$HOME/.local/bin/explorador-dual" \
      "$HOME/.local/share/applications/mx.hectorfe.HFFileExplorer.desktop" \
      "$HOME/.local/share/applications/mx.hectorfe.ExploradorForense.desktop" \
      "$HOME/.local/share/applications/explorador-forense.desktop" \
      "$HOME/.local/share/metainfo/mx.hectorfe.HFFileExplorer.metainfo.xml" \
      "$HOME/.local/share/metainfo/mx.hectorfe.ExploradorForense.metainfo.xml" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/hf-file-explorer.svg" \
      "$HOME/.local/share/icons/hicolor/scalable/apps/explorador-forense.svg"
echo "HF File Explorer desinstalado (su configuración queda en ~/.config/HectorFuentes)."
