# Estado actual

**Versión publicada:** 1.7 (28 de noviembre de 2026) · **Licencia:** GPL-3.0-or-later · **Plataforma probada:** Ubuntu 22.04 y 24.04 (Python 3 + PyQt5)

## Funciones terminadas

| Área | Estado | Notas |
|---|---|---|
| Doble panel, pestañas, vista plana, archivos ocultos | ✅ Estable | Desde 1.0 |
| Paneles móviles (arriba, abajo, lados, flotantes, en pestañas) y diseños guardados | ✅ Estable | 1.1 – 1.5 |
| Editor de permisos y propietario (con pkexec) | ✅ Estable | |
| Visor, metadatos (exiftool) y propiedades | ✅ Estable | |
| Detección de unidades externas y apertura automática | ✅ Estable | 1.2 |
| Protección en solo lectura predeterminada con escudo 🛡 | ✅ Estable | 1.6 |
| Favoritos con corazón y en el árbol | ✅ Estable | 1.3 – 1.4 |
| Certificación Digital Hash integrada | ✅ Estable | 1.6 |
| Pregunta al conectar: solo lectura / extracción / copia forense | ✅ Nuevo | 1.7 |
| Copia forense bit a bit (imagen .dd, dividida, clon, CD/DVD) | ✅ Nuevo | 1.7 — verificada bit a bit en pruebas |
| Extracción forense con manifiesto CSV y hashes verificables | ✅ Nuevo | 1.7 |
| Actas HTML/TXT y bitácoras selladas con SHA-256 | ✅ Nuevo | 1.7 |
| Paquete .deb, AppStream, página man | ✅ Estable | Lintian sin advertencias |
| Pruebas automáticas y GitHub Actions | ✅ Nuevo | 10 pruebas; construye el .deb en cada versión |

## Limitaciones conocidas

- La protección es **por software**: no reemplaza a un bloqueador de escritura físico.
- La copia forense genera imágenes **RAW (.dd)**; todavía no E01 ni AFF4.
- Solo hay paquete **.deb** (Ubuntu/Debian). Otras distribuciones deben ejecutarlo desde el código.
- La interfaz está solo en **español**.
- El montaje automático de GNOME puede montar la unidad antes que el programa; para evidencia original desactívelo (vea [Unidades externas](Unidades-externas-y-protección)).

¿Encontró un error? Repórtelo en [Issues](https://github.com/hfuentese/explorador-forense/issues/new/choose).
