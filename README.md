# Explorador Forense

[![Pruebas y paquete](https://github.com/hfuentese/explorador-forense/actions/workflows/pruebas.yml/badge.svg)](https://github.com/hfuentese/explorador-forense/actions/workflows/pruebas.yml)
[![Licencia: GPL v3](https://img.shields.io/badge/Licencia-GPL%20v3-blue.svg)](LICENSE)
[![Versión](https://img.shields.io/github/v/release/hfuentese/explorador-forense?label=versi%C3%B3n)](https://github.com/hfuentese/explorador-forense/releases)

**Administrador de archivos libre para Ubuntu/Linux con herramientas de informática forense.**

Desarrollado por **M.C. Héctor Fuentes Estolano**, Perito en Informática Forense · [hectorfe.com](https://hectorfe.com)

![Ventana principal en tema oscuro](docs/img/principal.png)

---

## ¿Qué es?

Explorador Forense combina un administrador de archivos de doble panel, con un flujo de trabajo inspirado en Directory Opus, con las herramientas que un perito necesita para manejar evidencia digital:

- **Al conectar una unidad** (memoria USB, disco externo, CD/DVD o tarjeta), el programa pregunta qué hacer:
  - **solo lectura**;
  - **extracción forense**: archivos con hash, manifiesto y acta;
  - **copia forense bit a bit**: imagen `.dd` o clon, con hash del origen y de la copia.
- **Bitácoras (logs)** opcionales con fecha, hora y zona horaria, selladas con SHA-256, y **actas de adquisición** en HTML y TXT.
- **Protección en solo lectura** de las unidades externas, activada de forma predeterminada. Un escudo 🛡 siempre visible indica si está activa y permite desactivarla.
- **Certificación Digital Hash integrada**: MD5, SHA1, CRC32, SHA-256, SHA-384 y SHA-512, marca de archivos idénticos y reportes en 7 formatos.
- **Dos paneles de archivos con pestañas** y paneles móviles: Favoritos, Carpetas, Visor, Propiedades, Metadatos y Hash.
- Copia verificada con SHA-256, editor de permisos, metadatos internos (exiftool) y detección de extensiones que no coinciden con el contenido.

## Instalación rápida

```bash
sudo apt install ./explorador-forense_1.7_all.deb
```

Descargue el `.deb` de la sección [**Releases**](https://github.com/hfuentese/explorador-forense/releases). Si tenía instalado *Explorador Dual Forense* (versión 1.6 o anterior), este paquete lo reemplaza y conserva su configuración.

Para construir el paquete desde el código:

```bash
./construir_deb.sh
```

Más detalles en [Instalación](docs/01-instalacion.md).

## Documentación

| # | Tema | Archivo |
|---|------|---------|
| 1 | Instalación, requisitos y desinstalación | [docs/01-instalacion.md](docs/01-instalacion.md) |
| 2 | Interfaz, paneles móviles y diseños de columnas | [docs/02-interfaz-y-paneles.md](docs/02-interfaz-y-paneles.md) |
| 3 | Navegación y operaciones con archivos | [docs/03-navegacion-y-operaciones.md](docs/03-navegacion-y-operaciones.md) |
| 4 | Permisos y propietario | [docs/04-permisos-y-propietario.md](docs/04-permisos-y-propietario.md) |
| 5 | Herramientas forenses | [docs/05-herramientas-forenses.md](docs/05-herramientas-forenses.md) |
| 6 | Certificación Digital Hash (integrada) | [docs/06-certificacion-digital-hash.md](docs/06-certificacion-digital-hash.md) |
| 7 | Unidades externas y protección en solo lectura | [docs/07-unidades-externas-y-proteccion.md](docs/07-unidades-externas-y-proteccion.md) |
| 8 | Favoritos | [docs/08-favoritos.md](docs/08-favoritos.md) |
| 9 | Preferencias | [docs/09-preferencias.md](docs/09-preferencias.md) |
| 10 | Atajos de teclado | [docs/10-atajos-de-teclado.md](docs/10-atajos-de-teclado.md) |
| 11 | Copia forense, extracción forense, actas y bitácoras | [docs/11-adquisicion-forense-y-bitacoras.md](docs/11-adquisicion-forense-y-bitacoras.md) |
| — | Historial de cambios (1.0 → 1.7) | [CHANGELOG.md](CHANGELOG.md) |
| — | Wiki: estado actual, hoja de ruta y preguntas frecuentes | [Wiki](https://github.com/hfuentese/explorador-forense/wiki) |

## Capturas

| Al conectar una unidad | Copia forense bit a bit |
|---|---|
| ![Unidad conectada](docs/img/unidad_conectada.png) | ![Copia forense](docs/img/copia_forense_resultado.png) |

| Unidad abierta en modo protegido | Certificación Digital Hash |
|---|---|
| ![USB protegida](docs/img/usb_protegida.png) | ![Certificación Digital Hash](docs/img/certificacion_digital_hash.png) |

| Metadatos y firma del archivo | Editor de permisos |
|---|---|
| ![Metadatos](docs/img/metadatos.png) | ![Permisos](docs/img/permisos.png) |

## Estructura del repositorio

```
ExploradorForense.py       Programa principal (PyQt5)
forense_adquisicion.py     Copia forense, extracción forense, actas y bitácoras
adquisicion_helper.py      Auxiliar que lee el dispositivo bit a bit (se ejecuta con pkexec cuando hace falta)
certificacion_core.py      Núcleo de Certificación Digital Hash (cálculo, idénticos, exportación)
certificacion_hash.py      Ventana integrada de Certificación Digital Hash
construir_deb.sh           Construye el paquete .deb
instalar.sh / desinstalar.sh   Instalación solo para el usuario actual (sin .deb)
explorador-forense.svg     Ícono
paquete/                   Lanzador, ficha AppStream, manual (man) y copyright del paquete
docs/                      Documentación y capturas
tests/                     Pruebas automáticas (python3 -m unittest discover -s tests)
.github/                   Plantillas de Issues y Pull Requests, y GitHub Actions (pruebas y .deb)
```

## Cómo contribuir

¡Las mejoras son bienvenidas! Puede reportar errores, proponer funciones o enviar cambios:

- **Errores y propuestas**: abra un [Issue](https://github.com/hfuentese/explorador-forense/issues/new/choose).
- **Ideas y preguntas**: use [Discussions](https://github.com/hfuentese/explorador-forense/discussions).
- **Código o documentación**: haga un *fork*, cree una rama y envíe un *Pull Request*. Lea antes [CONTRIBUTING.md](CONTRIBUTING.md), sobre todo las **reglas forenses** (nunca escribir en el origen, respetar la protección, no alterar fechas).
- **Problemas de seguridad o de integridad de la evidencia**: repórtelos en privado (vea [SECURITY.md](SECURITY.md)).

Participar implica aceptar el [Código de conducta](CODE_OF_CONDUCT.md).

## Aviso para uso pericial

- La copia forense **solo lee** el dispositivo de origen. Se recomienda **desmontarlo** antes de copiar; el diálogo lo ofrece de forma predeterminada.
- La protección en solo lectura del programa **no sustituye** a un bloqueador de escritura físico. Con evidencia original, active también **«Montar en solo lectura a nivel sistema»** y, de preferencia, desactive el automontaje de Ubuntu (vea [Unidades externas](docs/07-unidades-externas-y-proteccion.md)).

## Licencia

Explorador Forense es **software libre**: puede usarlo, estudiarlo, modificarlo y redistribuirlo bajo los términos de la **GNU General Public License, versión 3 o posterior** (GPL-3.0-or-later). Vea [LICENSE](LICENSE).

Copyright © 2026 M.C. Héctor Fuentes Estolano.

Se distribuye con la esperanza de que sea útil, pero **sin ninguna garantía**. Quien lo use en peritajes es responsable de validar sus resultados con los procedimientos de su laboratorio.

Certificación Digital Hash es una reimplementación independiente inspirada en HashMyFiles de NirSoft; no está afiliada a NirSoft. El flujo de trabajo de doble panel está inspirado en Directory Opus; no está afiliado a GP Software.
