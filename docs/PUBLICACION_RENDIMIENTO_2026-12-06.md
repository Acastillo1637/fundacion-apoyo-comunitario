# Publicación y comprobación de las mejoras de rendimiento

Fundación Apoyo Comunitario, PRO-12. Registro del 6 de diciembre de 2026, America/Santiago.

La versión **f8bbec51f61fcc8007d6d77fa4936ac9cbe1072f** quedó publicada a las **18:25:26 de Chile (21:25:26 UTC)** en [la plataforma](https://apoyo-comunitario.alumnos.itlopez.com). Incluye las mejoras de carga de `dd1ebc2` y el ajuste de compresión para el proxy institucional. Este registro complementa los ensayos anteriores y distingue las mediciones de API de la transferencia de recursos.

## Publicación comprobada

El [CI 47703331048](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47703331048) aprobó backend, frontend, despliegue y paquete. Los logs registran **440 pruebas backend** y **98 frontend**. Se verificaron **498 archivos** del artefacto por manifiesto, tamaño y SHA-256 antes de extraerlo. La publicación no requirió nuevas migraciones.

Se conservaron el entorno Python estable, el archivo privado de configuración y la versión anterior para reversión. Nginx aprobó su comprobación de sintaxis; los servicios fundacion, nginx y clamav-daemon quedaron activos. Salud live y ready respondieron 200. El preflight comprobó conexión a PostgreSQL, CA, Storage privado, SMTP y respuesta del antivirus; no acredita por sí solo recepción de un correo o análisis de un archivo nuevo.

La comprobación HTTP externa posterior mantuvo usuarios y documentos anónimos denegados con 403, login sin CSRF denegado con 403, respuestas de API sin almacenamiento en caché y ausencia de exposición del archivo .env.

## Resultados observados

| Medida | Antes, f48ec7a | Después | Alcance |
|---|---:|---:|---|
| JavaScript inicial transferido | 490774 bytes | 101980 bytes | Gzip confirmado externamente en f8bbec5 |
| CSS inicial transferido | 99065 bytes | 16967 bytes | Gzip confirmado externamente en f8bbec5 |
| Sesión autenticada | 1281–1283 ms | 962–963 ms | Dos lecturas HTTP por variante; después medido en dd1ebc2 |
| Convocatorias, listado compacto | 1754–1902 ms | 1275–1283 ms | Dos lecturas HTTP por variante; después medido en dd1ebc2 |
| Notificaciones | 810 ms | 806–809 ms | Sin mejora relevante de latencia en estas muestras |
| Resumen administrativo | 1596–1600 ms | 1434–1438 ms | Muestras puntuales, no prueba de carga |

Los dos recursos iniciales pasaron de **589839 a 118947 bytes transferidos**, alrededor de un **80 % menos**. El JavaScript descargado incluye ahora módulos separados para dashboard y solicitud pública. Esta reducción no equivale a que toda página sea 80 % más rápida: quedan la red, los datos y el trabajo del navegador.

Las lecturas HTTP se hicieron desde el mismo equipo, con una cuenta de prueba autorizada y cierre de sesión al terminar. Las mediciones anteriores y posteriores están en [el registro de dd1ebc2](evidencias/rendimiento-2026-12-06/publicacion-dd1ebc2.json); el ajuste final no cambió el código de consultas y su compresión se volvió a comprobar después de activar f8bbec5. No son percentiles de concurrencia ni tiempos de pintura de pantalla.

## Experiencia y seguridad conservadas

La portada puede presentarse mientras se valida la sesión; las rutas privadas esperan su validación. El menú anticipa una lectura admitida al apuntar o enfocar una sección, sin descargar todas las vistas. Los datos recientes en memoria se revalidan y se descartan ante escrituras, cierre de sesión o accesos denegados. No se cachean permisos ni elegibilidad para autorizar acciones.

El logo se sirve en WebP sin pérdida, con los mismos píxeles RGB y el PNG original de respaldo. La compresión se limita a recursos públicos de /assets/ y admite el proxy HTTP/1.0; no se añadió a las respuestas privadas. El cierre automático conserva bloqueos y auditoría, y no modifica la asistencia.

La revisión en navegador de dd1ebc2 comprobó logo cargado, acceso, dashboard, notificaciones, cambio de espacio, Página 2 de 2 y botones deshabilitados en actividades cerradas. No se enviaron invitaciones, aprobaron documentos ni confirmaron cupos durante esta revisión. El estado de negocio no se modificó para producir resultados de rendimiento; los accesos de prueba conservan su auditoría normal.

## Archivos de evidencia

| Archivo | Procedencia |
|---|---|
| [CI archivado](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/ci-resultados.json) | Consulta a GitHub Actions y resúmenes de sus logs para el commit publicado |
| [Controles HTTP](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/seguridad-http.json) | Respuestas observadas desde internet después de la activación final |
| [Recursos comprimidos](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/recursos-publicos.json) | Bytes recibidos y descomprimidos en f8bbec5, con Content-Encoding: gzip |
| [Verificación del servidor](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/verificacion-servidor.json) | Transcripción estructurada de los resultados observados en la terminal de publicación |
| [Revisión de manuales](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/revision-documental.json) | Ediciones, páginas y hashes de las copias finales renderizadas |
| [Manifiesto](evidencias/rendimiento-2026-12-06/publicacion-f8bbec5/manifest.json) | Integridad de este conjunto de evidencias |

El resumen de preparación, las capturas y los ensayos anteriores mantienen sus bytes, fecha y versión; no se renombraron como comprobaciones nuevas. Los respaldos históricos no se presentan como copias posteriores a esta publicación. Siguen pendientes las firmas, la custodia y las decisiones institucionales del acta. Los resultados no equivalen a certificación de seguridad ni garantizan carga instantánea.

Los documentos de entrega vigentes son [usuarios 1.5](MANUAL_USUARIOS.md) y [despliegue 1.4](DESPLIEGUE_PRO12.md). Sus copias PDF y Word, junto con las evidencias fechadas, están reunidas en [el índice de entrega](ENTREGA_PRO12.md).
