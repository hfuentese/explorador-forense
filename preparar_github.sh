#!/bin/bash
# Prepara y sube Explorador Forense a GitHub.
# Uso:  ./preparar_github.sh TU_USUARIO_DE_GITHUB
set -e
USUARIO="$1"
if [ -z "$USUARIO" ]; then
  echo "Uso: ./preparar_github.sh TU_USUARIO_DE_GITHUB"
  exit 1
fi
cd "$(dirname "$0")"
REPO="explorador-forense"
VER=$(grep -oP 'APP_VERSION = "\K[^"]+' ExploradorForense.py)

echo "== 1. Poniendo su usuario ($USUARIO) en las direcciones del proyecto"
grep -rl "TU_USUARIO_GITHUB" --exclude=preparar_github.sh . | xargs -r sed -i "s/TU_USUARIO_GITHUB/$USUARIO/g"

echo "== 2. Creando el repositorio local"
command -v git >/dev/null || sudo apt install -y git
[ -d .git ] || git init -b main
git config user.name  >/dev/null || git config user.name  "M.C. Héctor Fuentes Estolano"
git config user.email >/dev/null || git config user.email "perito@hectorfe.com"
git add -A
git diff --cached --quiet || git commit -m "Explorador Forense $VER: primera publicación como software libre (GPL-3.0)"

echo "== 3. Subiendo a GitHub"
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  if ! gh repo view "$USUARIO/$REPO" >/dev/null 2>&1; then
    gh repo create "$USUARIO/$REPO" --public --source . --remote origin \
      --description "Administrador de archivos para Ubuntu con herramientas de informática forense: copia y extracción forense, hashes, actas y bitácoras" \
      --homepage "https://hectorfe.com"
  fi
  git remote get-url origin >/dev/null 2>&1 || git remote add origin "https://github.com/$USUARIO/$REPO.git"
  git push -u origin main
  gh repo edit "$USUARIO/$REPO" --enable-issues --enable-discussions \
    --add-topic forensics --add-topic informatica-forense --add-topic file-manager --add-topic ubuntu \
    --add-topic linux --add-topic pyqt5 --add-topic hash --add-topic digital-forensics --add-topic espanol || true
  echo "== 4. Creando la versión v$VER (GitHub Actions construirá el .deb y lo adjuntará)"
  git tag -a "v$VER" -m "Explorador Forense $VER" 2>/dev/null || true
  git push origin "v$VER"
  echo
  echo "Listo: https://github.com/$USUARIO/$REPO"
else
  echo
  echo "No encontré la herramienta 'gh' con sesión iniciada. Haga esto:"
  echo "  1) Cree en https://github.com/new un repositorio PÚBLICO llamado '$REPO', SIN README, licencia ni .gitignore."
  echo "  2) Ejecute:"
  echo "     git remote add origin https://github.com/$USUARIO/$REPO.git"
  echo "     git push -u origin main"
  echo "     git tag -a v$VER -m 'Explorador Forense $VER' && git push origin v$VER"
  echo "  (o instale gh:  sudo apt install gh  &&  gh auth login  y vuelva a ejecutar este script)"
fi
