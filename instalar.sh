#!/bin/bash
# Instalador de Explorador Forense para Ubuntu
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
echo "== Instalando dependencias (pedirá su contraseña) =="
sudo apt update
sudo apt install -y python3-pyqt5 qttranslations5-l10n libimage-exiftool-perl udisks2 xorriso
APP="$HOME/.local/share/explorador-forense"
mkdir -p "$APP" "$HOME/.local/bin" "$HOME/.local/share/applications" "$HOME/.local/share/icons/hicolor/scalable/apps" "$HOME/.local/share/metainfo"
cp "$DIR/paquete/mx.hectorfe.ExploradorForense.metainfo.xml" "$HOME/.local/share/metainfo/"
rm -f "$HOME/.local/share/applications/explorador-forense.desktop"
cp "$DIR/ExploradorForense.py" "$DIR/certificacion_core.py" "$DIR/certificacion_hash.py" "$DIR/forense_adquisicion.py" "$DIR/adquisicion_helper.py" "$APP/"
cp "$DIR/explorador-forense.svg" "$HOME/.local/share/icons/hicolor/scalable/apps/"
cat > "$HOME/.local/bin/explorador-forense" <<EOS
#!/bin/bash
exec python3 "$APP/ExploradorForense.py" "\$@"
EOS
chmod +x "$HOME/.local/bin/explorador-forense"
cat > "$HOME/.local/share/applications/mx.hectorfe.ExploradorForense.desktop" <<EOS
[Desktop Entry]
Type=Application
Name=Explorador Forense
Comment=Administrador de archivos de doble panel con herramientas forenses
Exec=$HOME/.local/bin/explorador-forense %f
Icon=explorador-forense
Terminal=false
Categories=System;FileManager;Utility;
MimeType=inode/directory;
EOS
update-desktop-database "$HOME/.local/share/applications" 2>/dev/null || true
gtk-update-icon-cache "$HOME/.local/share/icons/hicolor" 2>/dev/null || true
echo
echo "Listo. Búsquelo en el menú de aplicaciones como 'Explorador Forense'"
echo "o ejecútelo con:  explorador-forense"
