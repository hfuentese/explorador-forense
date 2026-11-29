# Hoja de ruta

Ideas para las próximas versiones. **No tienen fecha comprometida**: el orden puede cambiar según las necesidades de los usuarios. Para proponer o votar una idea, abra una [Discussion](https://github.com/hfuentese/explorador-forense/discussions) o una [propuesta de mejora](https://github.com/hfuentese/explorador-forense/issues/new/choose).

## Próxima versión (1.8) — propuestas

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

- [ ] Traducción de la interfaz (inglés y otros idiomas) con Qt Linguist.
- [ ] Conexiones remotas (SFTP) en solo lectura.
- [ ] Migración a **PyQt6 / Qt 6**.

## Cómo se decide

1. Las propuestas se discuten en Issues o Discussions.
2. Se priorizan las que **protegen la integridad de la evidencia** y las que piden más usuarios.
3. Cada función nueva debe incluir pruebas y documentación (vea [Cómo contribuir](Cómo-contribuir)).
