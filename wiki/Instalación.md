# 1. Instalación, requisitos y desinstalación

## Requisitos

| Componente | Paquete de Ubuntu | ¿Obligatorio? |
|---|---|---|
| Python 3 | `python3` | Sí (viene con Ubuntu) |
| PyQt5 | `python3-pyqt5` | Sí |
| Traducción de Qt al español | `qttranslations5-l10n` | Recomendado |
| Metadatos internos (EXIF, PDF, Office, video) | `libimage-exiftool-perl` | Recomendado |
| Montaje de unidades en solo lectura | `udisks2` | Recomendado (viene con Ubuntu) |
| Cambiar permisos y leer dispositivos completos como administrador | `pkexec` | Recomendado (viene con Ubuntu); necesario para la copia forense |
| Grabar copias y extracciones en CD/DVD | `xorriso` | Opcional |

Se desarrolló para Ubuntu 24.04. Debería funcionar en otras distribuciones con Python 3 y PyQt5.

## Opción A — Paquete `.deb` (recomendada)

Descargue `explorador-forense_1.7_all.deb` desde **Releases** y, en la carpeta donde quedó el archivo, ejecute:

```bash
sudo apt install ./explorador-forense_1.7_all.deb
```

`apt` instala las dependencias obligatorias y las recomendadas. El programa aparece en el menú de aplicaciones como **Explorador Forense** y también se abre con el comando:

```bash
explorador-forense
```

> **Aviso del Centro de aplicaciones:** si instala el `.deb` con doble clic, Ubuntu puede avisar que el software «no proviene de una fuente confiable». Ese aviso aparece con cualquier `.deb` descargado fuera de los repositorios de Ubuntu. Si instala desde la terminal, el aviso no aparece.

### Actualizar

Instale el `.deb` nuevo con el mismo comando. Reemplaza la versión anterior y conserva su configuración.

> **Si tenía *Explorador Dual Forense* (versión 1.6 o anterior):** el paquete `explorador-forense` lo reemplaza solo. El comando anterior `explorador-dual` sigue funcionando, y la configuración, los favoritos y los diseños se conservan.

### Desinstalar

```bash
sudo apt remove explorador-forense
```

## Opción B — Instalación solo para su usuario (sin `.deb`)

```bash
chmod +x instalar.sh
./instalar.sh
```

Copia el programa en `~/.local/share/explorador-forense`, crea el comando `explorador-forense` en `~/.local/bin` y agrega el lanzador al menú. Para quitarlo:

```bash
./desinstalar.sh
```

## Opción C — Ejecutar sin instalar

```bash
sudo apt install python3-pyqt5
python3 ExploradorForense.py
```

## Construir el paquete `.deb`

```bash
./construir_deb.sh
```

El script toma la versión de `APP_VERSION` en `ExploradorForense.py`. Genera `explorador-forense_<versión>_all.deb` con:

- lanzador;
- ficha AppStream;
- ícono;
- manual (`man explorador-forense`);
- copyright, registro de cambios y sumas md5.

Para validar el paquete:

```bash
lintian explorador-forense_1.7_all.deb
appstreamcli validate --no-net paquete/mx.hectorfe.ExploradorForense.metainfo.xml
```

## Opciones de línea de comandos

```
explorador-forense [--bandeja] [carpeta]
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
| Inicio automático (si activó la vigilancia en segundo plano) | `~/.config/autostart/explorador-forense.desktop` |

Para volver a la configuración de fábrica, cierre el programa y borre esos archivos.
