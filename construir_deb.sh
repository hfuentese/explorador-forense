#!/bin/bash
# Construye el paquete .deb de Explorador Forense.  Uso:  ./construir_deb.sh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
VER=$(grep -oP 'APP_VERSION = "\K[^"]+' "$DIR/ExploradorForense.py")
B="$(mktemp -d)/explorador-forense_${VER}_all"
ID=mx.hectorfe.ExploradorForense
install -d "$B/DEBIAN" "$B/usr/bin" "$B/usr/share/explorador-forense" "$B/usr/share/applications" \
           "$B/usr/share/metainfo" "$B/usr/share/icons/hicolor/scalable/apps" \
           "$B/usr/share/doc/explorador-forense" "$B/usr/share/man/man1"
install -m 644 "$DIR/ExploradorForense.py" "$B/usr/share/explorador-forense/"
install -m 644 "$DIR/certificacion_core.py" "$DIR/certificacion_hash.py" "$DIR/forense_adquisicion.py" "$B/usr/share/explorador-forense/"
install -m 755 "$DIR/adquisicion_helper.py" "$B/usr/share/explorador-forense/"
printf '#!/bin/sh\nexec python3 /usr/share/explorador-forense/ExploradorForense.py "$@"\n' > "$B/usr/bin/explorador-forense"
chmod 755 "$B/usr/bin/explorador-forense"
ln -s explorador-forense "$B/usr/bin/explorador-dual"   # compatibilidad con el nombre anterior
install -m 644 "$DIR/paquete/$ID.desktop" "$B/usr/share/applications/"
install -m 644 "$DIR/paquete/$ID.metainfo.xml" "$B/usr/share/metainfo/"
install -m 644 "$DIR/explorador-forense.svg" "$B/usr/share/icons/hicolor/scalable/apps/"
install -m 644 "$DIR/paquete/copyright" "$B/usr/share/doc/explorador-forense/"
gzip -9n -c "$DIR/paquete/explorador-forense.1" > "$B/usr/share/man/man1/explorador-forense.1.gz"
{
  echo "explorador-forense ($VER) noble; urgency=medium"
  echo
  echo "  * Versión $VER. Ver CHANGELOG.md para el detalle de cambios."
  echo
  echo " -- M.C. Hector Fuentes Estolano <perito@hectorfe.com>  $(date -R)"
} | gzip -9n > "$B/usr/share/doc/explorador-forense/changelog.gz"
chmod 644 "$B/usr/share/man/man1/explorador-forense.1.gz" "$B/usr/share/doc/explorador-forense/changelog.gz"
ln -s explorador-forense.1.gz "$B/usr/share/man/man1/explorador-dual.1.gz"
SIZE=$(du -sk --exclude=DEBIAN "$B" | cut -f1)
cat > "$B/DEBIAN/control" <<EOC
Package: explorador-forense
Version: $VER
Section: utils
Priority: optional
Architecture: all
Installed-Size: $SIZE
Depends: python3, python3-pyqt5
Provides: explorador-dual
Conflicts: explorador-dual
Replaces: explorador-dual
Recommends: udisks2, xorriso, qttranslations5-l10n, libimage-exiftool-perl, pkexec | policykit-1
Maintainer: M.C. Hector Fuentes Estolano <perito@hectorfe.com>
Homepage: https://hectorfe.com
Description: administrador de archivos con herramientas forenses
 Explorador Forense (antes Explorador Dual Forense) es un administrador de
 archivos de doble panel con
 paneles moviles: visor, propiedades, metadatos, hash y favoritos. Integra
 Certificacion Digital Hash (MD5, SHA1, CRC32, SHA-256, SHA-384, SHA-512),
 editor de permisos, vista plana, copia verificada, listados forenses y
 proteccion en solo lectura de memorias USB, CD/DVD y discos externos,
 copia forense bit a bit, extraccion forense, actas y bitacoras.
EOC
(cd "$B" && find usr -type f -exec md5sum {} + > DEBIAN/md5sums)
chmod 644 "$B/DEBIAN/control" "$B/DEBIAN/md5sums"
find "$B" -type d -exec chmod 755 {} +
dpkg-deb --root-owner-group --build "$B" "$DIR/explorador-forense_${VER}_all.deb"
echo "Paquete listo: $DIR/explorador-forense_${VER}_all.deb"
