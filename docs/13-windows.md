# 13. HF File Explorer en Windows

Desde la versión 1.9, HF File Explorer funciona también en **Windows 10 y 11 (64 bits)**. Es el mismo programa y el mismo proyecto que la versión de Linux: el código común se comparte, y lo que depende del sistema operativo está en `plataforma.py`.

## Instalar

1. Descargue `hf-file-explorer_<versión>_windows_setup.exe` de la [última versión en Releases](https://github.com/hfuentese/hf-file-explorer/releases/latest).
2. Ábralo. Si Windows muestra **«Windows protegió su PC»**, pulse **Más información → Ejecutar de todas formas**. El aviso aparece porque el instalador todavía no tiene firma digital; el programa es el mismo que se construye a la vista de todos en GitHub Actions.
3. Elija el idioma del instalador y siga los pasos. De forma predeterminada se instala **solo para su usuario**, sin pedir permisos de administrador. Si quiere instalarlo para todos los usuarios del equipo, el instalador le ofrece esa opción.
4. Ábralo desde el menú Inicio: **HF File Explorer**.

Para desinstalarlo: *Configuración → Aplicaciones → HF File Explorer → Desinstalar*.

## Qué funciona en Windows

| Función | Windows |
|---|---|
| Doble panel, pestañas, paneles móviles y diseños | ✅ |
| Visor, propiedades y metadatos | ✅ |
| Favoritos y árbol de carpetas (con las unidades C:, D:…) | ✅ |
| Menú **Unidades**: abrir cualquier unidad del equipo, incluidas memorias USB | ✅ |
| Hash (MD5, SHA1, SHA-256…), copia verificada y listados forenses | ✅ |
| Certificación Digital Hash | ✅ (sin «Agregar archivos de un proceso») |
| Renombrado masivo, búsqueda, comparar paneles | ✅ |
| Proteger un panel en solo lectura (candado) | ✅ |
| Bitácora general de actividad | ✅ |
| 10 idiomas y temas claro/oscuro (sigue el modo oscuro de Windows) | ✅ |
| Dueño del archivo (DOMINIO\usuario) y fecha de creación | ✅ |
| Editar permisos (F4) | ⏳ Próximamente: Windows usa permisos NTFS, distintos a los de Linux |
| Detectar y proteger automáticamente las memorias USB al conectarlas | ⏳ Etapa 2 |
| Copia forense bit a bit y extracción forense | ⏳ Etapa 3 |

Las funciones que aún no están disponibles aparecen desactivadas en el menú, con un aviso que lo explica.

## Diferencias que conviene saber

- **Fecha de cambio de metadatos (ctime).** Windows no la registra como Linux. En propiedades y metadatos aparece como «No registrada por el sistema de archivos». La **fecha de creación** sí se muestra.
- **Último acceso (atime).** Windows puede actualizarla al leer un archivo; en Linux el programa usa `O_NOATIME` para evitarlo. Para evidencia original use siempre un bloqueador de escritura físico.
- **Hash.** Los archivos se leen en modo binario, así que el hash es idéntico al de cualquier otra herramienta (`certutil -hashfile`, `Get-FileHash`) y al que da la versión de Linux.
- **Nombres de archivo.** Windows no permite `\ / : * ? " < > |` ni nombres como `CON` o `NUL`; el programa lo avisa al renombrar.
- **Metadatos internos.** Para verlos todos, descargue exiftool de [exiftool.org](https://exiftool.org) y agréguelo al PATH de Windows.

## Dónde se guarda la configuración

| Qué | Dónde |
|---|---|
| Explorador (paneles, diseño, favoritos, preferencias) | Registro de Windows: `HKEY_CURRENT_USER\Software\HectorFuentes\ExploradorDual` |
| Certificación Digital Hash | `%USERPROFILE%\.config\certificaciondigital\CertificacionDigital.cfg` |
| Errores inesperados (para reportarlos) | `%USERPROFILE%\.cache\hf-file-explorer\errores.log` |

Si encuentra un error, adjunte `errores.log` al [reporte](https://github.com/hfuentese/hf-file-explorer/issues/new/choose).

## Cómo se construye

GitHub Actions, en una máquina con Windows:

1. Ejecuta las pruebas automáticas y un diagnóstico que abre la ventana y todos los diálogos.
2. Crea el ejecutable con **PyInstaller** (no hace falta tener Python instalado para usar el programa).
3. Comprueba que el ejecutable arranca.
4. Crea el instalador con **Inno Setup** (`windows/instalador.iss`).
5. Publica el instalador en Releases junto con el `.deb` de Linux.

Para construirlo en su propia PC con Windows:

```powershell
python -m pip install "PyQt5>=5.15,<5.16" pyinstaller
python -m PyInstaller --noconfirm --windowed --name "HF File Explorer" --icon windows\hf-file-explorer.ico `
  --add-data "idiomas\*.json;idiomas" --add-data "hf-file-explorer.svg;." `
  --add-data "iconos\hf-file-explorer-256.png;iconos" --hidden-import PyQt5.QtSvg HFFileExplorer.py
& "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" /DAppVersion=1.9 windows\instalador.iss
```

El instalador queda en `dist\`.
