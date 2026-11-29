## ¿Qué cambia?

<!-- Describa el cambio y por qué es útil. Si resuelve un Issue escriba: Cierra #123 -->

## ¿Cómo se probó?

<!-- Pasos que siguió, sistema operativo y capturas si cambia la interfaz (sin datos reales de casos). -->

## Lista de verificación

- [ ] `python3 -m pyflakes *.py tests/*.py` no muestra advertencias
- [ ] `python3 -m unittest discover -s tests` pasa
- [ ] No escribe en dispositivos de origen ni en ubicaciones protegidas (usa `guard()`)
- [ ] No altera fechas de la evidencia (lectura con `O_NOATIME`, `copystat` al copiar)
- [ ] Las operaciones nuevas que modifican archivos se registran en la bitácora (`audit`)
- [ ] Agregué el cambio en `CHANGELOG.md`, sección «Sin publicar»
- [ ] Actualicé la documentación en `docs/` si cambia el uso
