# Rendimiento de la plataforma

## Mejoras publicadas el 06-12-2026

Versión publicada vigente: **f8bbec5**, con [CI 47703331048 aprobado](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47703331048), 498 archivos verificados y sin nuevas migraciones. El [registro de publicación y sus evidencias](PUBLICACION_RENDIMIENTO_2026-12-06.md) distingue la activación final de las mediciones HTTP realizadas en dd1ebc2. La sesión autenticada medida desde internet bajó de 1281–1283 ms a 962–963 ms; las convocatorias, de 1754–1902 ms a 1275–1283 ms. Notificaciones se mantuvo alrededor de 0,81 s y el resumen alrededor de 1,44 s: no se presenta una mejora uniforme en todas las consultas.

La compresión necesitó admitir peticiones reenviadas y HTTP/1.0 del proxy institucional, únicamente en `/assets/`. Tras ese ajuste y `nginx -t` correcto, la comprobación externa obtuvo **101980 bytes de JavaScript y 16967 de CSS**, ambos con Content-Encoding: gzip, frente a 490774 y 99065 bytes sin compresión en la versión anterior. Los dos recursos iniciales se redujeron aproximadamente un **80 %** en transferencia. Los resultados de antes y después se conservan en [la evidencia de publicación](evidencias/rendimiento-2026-12-06/publicacion-dd1ebc2.json). La compresión se confirmó nuevamente en f8bbec5; las mediciones conservan su versión de origen.

Se midió la web publicada `f48ec7a` antes de estos cambios: portada 37 ms, sesión autenticada 1281–1283 ms, notificaciones 810 ms, listado compacto de convocatorias 1754–1902 ms y resumen administrativo 1596–1600 ms. Son muestras puntuales desde este equipo, no percentiles de carga ni una garantía para todas las redes. JavaScript (490774 bytes) y CSS (99065 bytes) llegaron sin Content-Encoding pese a solicitar gzip.

Mejoras activas en la versión publicada:

- El usuario, la existencia de sus perfiles y el estado de enrolamiento MFA se leen juntos. Se mantienen cuenta activa, versión de sesión y permisos actuales en cada petición, sin caché de autorización. Las sesiones del backend anterior siguen siendo compatibles.
- La comparación de la lectura de usuario y su respuesta de sesión contra Supabase pasó de **5 consultas, 916/908 ms**, a **3 consultas, 548/546 ms**, con respuestas equivalentes. Esto mide esa lectura, no toda la navegación ni el endpoint HTTP completo.
- El cierre automático evita abrir una transacción cuando no hay convocatorias vencidas. Cuando sí las hay, vuelve a comprobarlas bajo bloqueo y conserva una transición y auditoría por actividad. Las tarjetas obtienen el total en su misma consulta; una página posterior vacía conserva su total mediante una lectura adicional.
- La portada pública se presenta mientras se valida la sesión. Las rutas privadas continúan bloqueadas hasta completar esa validación. Dashboard y solicitud pública se descargan como módulos separados, en lugar de incluirlos siempre en el JavaScript inicial.
- Al apuntar o enfocar una sección del menú se anticipa una sola lectura admitida, sin precargar todas las vistas. Utiliza los snapshots privados en memoria ya existentes, vuelve a validar al entrar y descarta datos ante escrituras, cierre o denegación. No anticipa acciones, documentos binarios ni configuración de seguridad.
- El contador y la página inicial de notificaciones utilizan la misma URL para compartir lecturas simultáneas; cambiar de espacio no vuelve a descargar el mismo contador.
- El logo tiene una alternativa WebP **sin pérdida y con los mismos píxeles RGB**, 748864 bytes frente a 1448098 del PNG. Se conserva el original como respaldo del navegador y su diseño oficial no cambia.
- Nginx comprime únicamente JavaScript y CSS públicos de `/assets/` y conserva los recursos de marca en caché durante siete días. No se añade caché ni compresión a respuestas privadas o con tokens. La plantilla debe instalarse y pasar `nginx -t` antes de recargar; editarla en Git no modifica el servidor activo.

Validación local: **440 pruebas backend aprobadas en PostgreSQL temporal**, incluidas concurrencia, caducidad y MFA; **98 frontend aprobadas** y compilación de producción correcta. La compilación separa aproximadamente 318 KB de JavaScript inicial de 164 KB del dashboard; gzip estima unos 101 KB para el inicial. El tamaño comprimido de compilación no acredita que el proxy publicado ya lo esté comprimiendo. La compresión pública quedó comprobada en f8bbec5 y se conserva por separado de la estimación de compilación.

La reducción de esperas no convierte las operaciones remotas en instantáneas: la primera lectura aún depende de la latencia a Supabase. No se cambiaron proveedor, datos, cupos ni controles de seguridad para ocultar esa latencia.

## Mediciones anteriores

React corre en el equipo, pero Django consulta PostgreSQL en Supabase por internet. El 13 de noviembre de 2026 cada viaje a la base demoró aproximadamente entre 130 y 160 ms. La mayoría del tiempo de las vistas correspondía a esas consultas, incluso con el pool de conexiones funcionando.

Se midieron peticiones autenticadas pasando por el middleware de sesiones y permisos, con una cuenta ficticia. Los tiempos varían con la red; el número de consultas permite comparar el cambio sin confundirlo con esa variación.

| Vista | Consultas antes | Consultas después |
|---|---:|---:|
| Sesión | 7 | 6 |
| Dashboard de administración | 9 | 7 |
| Dashboard de operaciones | 12 | 8 |
| Usuarios | 10 | 6 |
| Tarjetas de eventos | 12 | 5 |
| Solicitudes | 6 | 5 |
| Directorio | 6 | 5 |
| Revisión documental | 6 | 5 |

Las tarjetas de eventos usan `compact=1`. Los detalles mantienen sus requisitos, posiciones e historiales, cargados al abrir el evento. Los totales del dashboard se calculan junto con sus vistas previas; las ventanas SQL cuentan también las filas que quedan fuera del límite de la vista previa.

El inicio del voluntario usa `GET /api/volunteer-overview/` para cargar únicamente sus datos, nombres de habilidades y profesiones, últimas versiones documentales, primeras cuatro participaciones y disponibilidad. Reemplaza seis peticiones que repetían comprobaciones de sesión y perfil. El editor de disponibilidad recibe el horario inicial y sigue guardándolo mediante su endpoint habitual.

Los permisos directos y de grupos se reúnen en una consulta por instancia de usuario. Se mantienen las comprobaciones de actividad, MFA, versión de sesión y autorizaciones. Se conserva el backend anterior para que las sesiones existentes sigan funcionando. No se cachean los permisos entre peticiones.

Los contadores de límites de uso usan un incremento atómico en la base compartida. Su limpieza se ejecuta como máximo una vez cada 15 minutos por proceso, en lugar de borrar registros en cada acción. Las pruebas de PostgreSQL verifican que solicitudes simultáneas no pierdan incrementos.

Las acciones de participación también reúnen sus requisitos documentales en consultas por conjunto y comprueban horario y excepciones juntos. Mantienen sus bloqueos de evento/perfil, las comprobaciones actuales dentro de la transacción y la revisión de cupos al confirmar; no reutilizan una evaluación de candidatos de otra petición.

Al volver a una sección, el frontend puede presentar una copia reciente de la respuesta mientras vuelve a consultarla. Esta copia vive únicamente en memoria, vence a los 60 segundos, tiene un máximo de 100 entradas y se copia antes de entregarla a formularios. Se descarta al comenzar y terminar cualquier escritura, al iniciar o cerrar sesión y ante un acceso denegado. Una respuesta antigua en vuelo no puede volver a poblarla después de guardar. Actualizar siempre consulta al servidor; no se sustituyen las comprobaciones del backend con datos de la copia.

La primera carga aún depende de la conexión a Supabase. El pool sigue limitado a cuatro conexiones por proceso; no se aumentó para ocultar las demoras. No hay cambios de base de datos ni es necesario migrar datos para estas optimizaciones.


## Matching y contadores — 15-11-2026

La medición de lectura sobre el lote DEMO compartido encontró 15 consultas consecutivas de matching, con aproximadamente 130–160 ms por ida y vuelta a Supabase. Se agregó una lectura específica de PostgreSQL con subconsultas correlacionadas para reunir habilidades, últimos documentos relevantes, franjas compatibles, excepciones, cruces confirmados, experiencia y participación existente. Posición/requisitos, política y perfiles requieren tres consultas en total. SQLite mantiene el camino portátil.

La misma función de elegibilidad procesa ambos caminos. Solo se agrupan lecturas de una recomendación; las escrituras, permisos, restricciones y comprobaciones transaccionales de invitación/confirmación siguen usando información actual. No se añadió caché de elegibilidad entre peticiones. Las pruebas comparan ambas respuestas con documentos heredados, versiones nuevas pendientes, indisponibilidad y cruces, y comprueban el límite de tres consultas en PostgreSQL.

Actualización 25-11-2026: el cálculo base conserva sus tres lecturas. La respuesta añade el estado persistido de WhatsApp con una consulta de contactos para la página y, cuando existen contactos, una consulta de los últimos eventos de auditoría por contacto/acción mediante ventanas SQL. No se hace una consulta por candidato ni se carga todo el historial. La prueba de la respuesta completa cuenta cuatro consultas sin contactos; con contactos se añade una lectura de auditoría por lote, independiente de cuántos intentos de apertura existan.

Comparación sobre los mismos 22 perfiles y una conexión ya abierta, dos lecturas por variante: camino anterior 2417/2401 ms y 15 consultas; agrupado 491/492 ms y tres consultas. Es el tiempo del cálculo/lectura, no una medición de toda la página ni una garantía para otras redes o cargas; el establecimiento inicial de conexión y la autenticación agregan tiempo.

Los contadores de participantes se reúnen en un agregado y la capacidad se calcula con las funciones ya cargadas. El matching solicita `compact=1` en el listado de participantes, sin calcular otra vez la elegibilidad que ya obtiene de los candidatos. El registro completo de participantes conserva su evaluación normal. Al alternar el filtro, el mapa permanece montado durante la actualización, muestra el estado de carga y descarta respuestas anteriores que llegan fuera de orden. Los snapshots de presentación existentes mantienen su vencimiento y descarte tras escrituras; no autorizan operaciones.
