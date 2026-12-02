# Preguntas frecuentes

**¿El programa modifica la memoria USB al abrirla?**
No, si la protección está activa (escudo 🛡 verde): el panel queda en solo lectura y las lecturas usan `O_NOATIME`. Para evidencia original active además «Montar en solo lectura a nivel sistema» en Preferencias. Vea [Unidades externas y protección](Unidades-externas-y-protección).

**¿Cuál es la diferencia entre copia forense y extracción forense?**
La **copia forense** (adquisición física) copia el dispositivo completo bit a bit, incluido el espacio libre y lo borrado. La **extracción forense** (adquisición lógica) copia solo los archivos y carpetas elegidos, con su hash y sus fechas. Vea [Copia y extracción forense](Copia-y-extracción-forense).

**¿Por qué me pide la contraseña al hacer una copia forense?**
Leer el dispositivo completo requiere permisos de administrador; el programa los pide con `pkexec` solo para esa lectura.

**¿Dónde quedan las bitácoras?**
De forma predeterminada en `~/Documentos/Bitacoras_Forenses`. Se puede cambiar en Preferencias.

**¿Cómo verifico una extracción después?**
En la carpeta de la extracción ejecute `sha256sum -c hashes.sha256`.

**Tenía instalado «Explorador Forense» o «Explorador Dual Forense». ¿Pierdo mi configuración?**
No. HF File Explorer los reemplaza y conserva configuración, favoritos y diseños. Los comandos `explorador-forense` y `explorador-dual` siguen funcionando.

**¿Por qué cambió de nombre?**
«Forense» asustaba a muchos usuarios que solo buscan un buen explorador de archivos. HF File Explorer conserva todas las herramientas forenses y es más fácil de recordar.

**¿Cómo cambio el idioma?**
En **Ver → 🌐 Idioma / Language** o en **Preferencias → Idioma**. El programa se reinicia para aplicarlo. Vea [Idiomas](Idiomas).

**¿Lo puedo usar en un peritaje?**
Sí, bajo su responsabilidad: valide los resultados con los procedimientos de su laboratorio. El programa no sustituye a un bloqueador de escritura físico.

**¿Cómo reporto un error?**
En [Issues](https://github.com/hfuentese/explorador-forense/issues/new/choose). Los problemas de seguridad o de integridad de la evidencia se reportan en privado (vea SECURITY.md en el repositorio).
