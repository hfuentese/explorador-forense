# Hoja de ruta

Ideas para las próximas versiones. **No tienen fecha comprometida**: el orden puede cambiar según las necesidades de los usuarios. Para proponer o votar una idea, abra una [Discussion](https://github.com/hfuentese/hf-file-explorer/discussions) o una [propuesta de mejora](https://github.com/hfuentese/hf-file-explorer/issues/new/choose).

## Windows

- [x] ~~Etapa 1: el programa funciona en Windows con instalador~~ — hecho en la 1.9.
- [ ] Etapa 2: detectar memorias USB al conectarlas y protegerlas en solo lectura; editor de permisos NTFS.
- [ ] Etapa 3: copia forense bit a bit y extracción forense en Windows.
- [ ] Firma digital del instalador.

## macOS

- [ ] Versión para Mac con instalador `.dmg`.

## Próxima versión — propuestas

- [ ] Exportar el **acta de adquisición en PDF** además de HTML y TXT.
- [ ] **Firma GPG opcional** de actas y bitácoras, además del sello SHA-256.
- [ ] Detección de **bloqueadores de escritura físicos** y anotación en el acta.
- [ ] Plantillas de acta personalizables (logotipo, datos del perito y del laboratorio).
- [ ] Mostrar en la barra de estado el hash del archivo seleccionado bajo demanda.

## Mediano plazo

- [ ] Formatos de imagen **E01 (EWF)** y, si es viable, **AFF4**, con metadatos del caso.
- [ ] **Línea de tiempo** (timeline) de fechas MAC de una carpeta o una imagen.
- [ ] Montar imágenes `.dd` en solo lectura desde el propio programa (loop device).
- [ ] Búsqueda por firma de archivo (magic bytes) y por listas de hashes conocidos.
- [ ] Paquetes **AppImage** y **Flatpak** para otras distribuciones.

## Largo plazo

- [x] ~~Traducción de la interfaz~~ — hecho en la 1.8 (10 idiomas).
- [ ] Documentación y wiki en inglés.
- [ ] Más idiomas (italiano, japonés, coreano, árabe…) con ayuda de la comunidad.
- [ ] Conexiones remotas (SFTP) en solo lectura.
- [ ] Migración a **PyQt6 / Qt 6**.

## Cómo se decide

1. Las propuestas se discuten en Issues o Discussions.
2. Se priorizan las que **protegen la integridad de la evidencia** y las que piden más usuarios.
3. Cada función nueva debe incluir pruebas y documentación (vea [Cómo contribuir](Cómo-contribuir)).
