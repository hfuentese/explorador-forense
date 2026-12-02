# 1. Instalación, requisitos y desinstalación

## Requisitos

| Componente | Paquete de Ubuntu | ¿Obligatorio? |
|---|---|---|
| Python 3 | `python3` | Sí (viene con Ubuntu) |
| PyQt5 | `python3-pyqt5` | Sí |
| Iconos SVG de Qt | `libqt5svg5` | Sí |
| Traducción de los botones estándar de Qt (Aceptar, Cancelar…) | `qttranslations5-l10n` | Recomendado |
| Letras para chino | `fonts-noto-cjk` | Solo si usa la interfaz en chino |
| Metadatos internos (EXIF, PDF, Office, video) | `libimage-exiftool-perl` | Recomendado |
| Montaje de unidades en solo lectura | `udisks2` | Recomendado (viene con Ubuntu) |
| Cambiar permisos y leer dispositivos completos como administrador | `pkexec` | Recomendado (viene con Ubuntu); necesario para la copia forense |
| Grabar copias y extracciones en CD/DVD | `xorriso` | Opcional |

Se desarrolló para Ubuntu 24.04. Debería funcionar en otras distribuciones con Python 3 y PyQt5.

## Opción A — Paquete `.deb` (recomendada)

Descargue `hf-file-explorer_1.8.1_all.deb` desde la [última versión en Releases](https://github.com/hfuentese/hf-file-explorer/releases/latest) y, en la carpeta donde quedó el archivo, ejecute:

```bash
sudo apt install ./hf-file-explorer_1.8.1_all.deb
```

`apt` instala las dependencias obligatorias y las recomendadas. El programa aparece en el menú de aplicaciones como **HF File Explorer** y también se abre con el comando:

```bash
hf-file-explorer
```

> **Aviso del Centro de aplicaciones:** si instala el `.deb` con doble clic, Ubuntu puede avisar que el software «no proviene de una fuente confiable». Ese aviso aparece con cualquier `.deb` descargado fuera de los repositorios de Ubuntu. Si instala desde la terminal, el aviso no aparece.

### Actualizar

Instale el `.deb` nuevo con el mismo comando. Reemplaza la versión anterior y conserva su configuración.

> **Si tenía *Explorador Forense* (1.7) o *Explorador Dual Forense* (1.6 o anterior):** el paquete `hf-file-explorer` lo reemplaza solo. Los comandos anteriores `explorador-forense` y `explorador-dual` siguen funcionando, y la configuración, los favoritos y los diseños se conservan.

### Desinstalar

```bash
sudo apt remove hf-file-explorer
```

## Opción B — Instalación solo para su usuario (sin `.deb`)

```bash
chmod +x instalar.sh
./instalar.sh
```

Copia el programa en `~/.local/share/hf-file-explorer`, crea el comando `hf-file-explorer` en `~/.local/bin` y agrega el lanzador al menú. Para quitarlo:

```bash
./desinstalar.sh
```

## Opción C — Ejecutar sin instalar

```bash
sudo apt install python3-pyqt5
python3 HFFileExplorer.py
```

## Construir el paquete `.deb`

```bash
./construir_deb.sh
```

El script toma la versión de `APP_VERSION` en `HFFileExplorer.py`. Genera `hf-file-explorer_<versión>_all.deb` con:

- lanzador;
- ficha AppStream;
- ícono;
- manual (`man hf-file-explorer`);
- copyright, registro de cambios y sumas md5.

Para validar el paquete:

```bash
lintian hf-file-explorer_1.8.1_all.deb
appstreamcli validate --no-net paquete/mx.hectorfe.HFFileExplorer.metainfo.xml
```

## Opciones de línea de comandos

```
hf-file-explorer [--bandeja] [carpeta]
```

| Opción | Efecto |
|---|---|
| `carpeta` | Abre esa carpeta en el Panel 1 |
| `--bandeja` | Inicia en segundo plano, sin mostrar la ventana, para vigilar unidades externas. Lo usa el inicio automático. |

Solo se ejecuta una copia del programa. Si ya está abierto y lo vuelve a abrir, se muestra la ventana existente y, si indicó una carpeta, se abre ahí.

## Dónde se guarda la configuración

| Qué | Archivo |
|---|---|
| Explorador (paneles, diseño, favoritos, preferencias) | `~/.config/HectorFuentes/ExploradorDual.conf` |
| Certificación Digital Hash (columnas, tipos de hash, opciones) | `~/.config/certificaciondigital/CertificacionDigital.cfg` |
| Inicio automático (si activó la vigilancia en segundo plano) | `~/.config/autostart/hf-file-explorer.desktop` |

Para volver a la configuración de fábrica, cierre el programa y borre esos archivos.
