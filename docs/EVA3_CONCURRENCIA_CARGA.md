# Preparación EVA 3: concurrencia y carga

Estado: **cambios locales para revisión**, 5 de diciembre de 2026. Sin commit, push, publicación ni migraciones contra Supabase o el servidor del curso. Esta preparación no sustituye el [acta de entrega](ACTA_ENTREGA_PRO12.md) ni sus evidencias históricas.

## Protecciones conservadas y riesgos corregidos

Ya existían restricciones de correo sin distinguir mayúsculas, envío de solicitudes con UUID único, una participación y un seguimiento por evento/voluntario, transacciones, bloqueos de evento → usuario → perfil, revisiones optimistas, auditoría, requisitos documentales y validación de cupos al confirmar. La revisión documental ya impedía sobrescribir una decisión. Los pesos del matching ya tenían bloqueo, revisión y restricción de suma 100. Se conservaron estos mecanismos.

El matching PostgreSQL ya utiliza lectura agrupada y tiene pruebas de equivalencia y consultas acotadas. No se cambiaron sus criterios, ponderaciones, desempates, requisitos ni cálculo de distancia. No se agregaron índices generales sin evidencia de necesidad ni caché de cupos, permisos o disponibilidad.

Cambios implementados:

| Riesgo | Corrección |
|---|---|
| Ráfagas generales de API sin presupuesto compartido por usuario | Contadores atómicos en la tabla RateBucket existente, independientes de la memoria de cada worker. Lecturas, escrituras y matching tienen presupuestos separados. |
| El hash de contraseñas retenía conexiones mientras consumía CPU | Se devuelve la conexión al pool en autocommit antes de calcular/verificar el hash; no se liberan transacciones atómicas o manuales. Se conservan el algoritmo y coste de Django y se releen las credenciales y activación antes de autenticar. No se aumentó el pool. |
| Diez accesos de cuentas diferentes podían consumir el límite estricto de una misma IP | Login: diez intentos por cuenta en 15 minutos, compartidos entre IP; límite adicional de red de 300 en 15 minutos. No se confía en cabeceras de IP enviadas por el cliente. |
| Solicitantes y cargas documentales compartían límites por IP | Sus límites específicos se aplican ahora al usuario autenticado. |
| Repetición de creación de convocatorias ante respuesta perdida | Cabecera Idempotency-Key, UUID único y huella de actor, solicitud y contenido validado. Mismo envío devuelve el evento; reutilizar la clave con otro contenido produce 409. Una solicitud puede seguir generando actividades distintas con claves distintas. |
| Doble clic antes del siguiente render de React | Un mismo envío por método/ruta/contenido no se duplica en el cliente; se admiten envíos distintos a una misma colección, con liberación al terminar, sin reintentos automáticos. Se mantienen los botones y modales existentes. |
| Respuestas antiguas reemplazaban datos de otro evento/página | Cancelación y control de versión de lecturas en candidatos, participantes, contactos y catálogos. |
| Ediciones simultáneas de catálogos podían sobrescribirse | Revisión de habilidades, profesiones y tipos documentales, validada bajo bloqueo y enviada por el formulario administrativo. |
| Espera de red sin límite en el cliente | Timeout de 45 segundos, incluida la lectura JSON; el mensaje pide comprobar el resultado antes de repetir una escritura. Abortarla en el navegador no revierte el servidor. |
| Storage mantenía bloqueado el perfil durante la transferencia externa | La transferencia ocurre antes del bloqueo; cuota, tipo activo y siguiente versión se revalidan en una transacción breve. Si la transacción falla se intenta retirar el objeto sin referencia. |
| Finalización automática retenía todos los eventos vencidos | Lotes de hasta 100, ordenados y con SKIP LOCKED en PostgreSQL para no esperar registros atendidos por otro worker. |
| Bloqueo o conexión fallida podía devolver un error genérico | Deadlock, conflicto de serialización y bloqueo no disponible se traducen a 409; fallos operativos de conexión a 503. No se reintentan escrituras. |
| Diagnóstico con riesgo de registrar datos sensibles | Registro de método, estado y duración para respuestas 409/429/5xx y solicitudes de al menos dos segundos, sin URI, SQL, cuerpo, correo, documentos ni tokens. |

La huella de creación admite los objetos de catálogo que entrega la validación del serializer; se probó con una habilidad obligatoria, además de las carreras de escritura.

## Límites de API

| Tipo | Presupuesto |
|---|---|
| Lectura autenticada | 600 por usuario/minuto |
| Escritura autenticada | 120 por usuario/minuto |
| Candidatos de matching | 30 por usuario/minuto |
| API anónima general | 240 lecturas y 600 escrituras por red/minuto, además de límites específicos |
| Login | 10 por cuenta y 300 por red/15 minutos |
| Cargas documentales | 20 por usuario/15 minutos, además de cuota y análisis |
| Solicitudes de una cuenta solicitante | 5 por usuario/15 minutos |

Las ventanas son fijas: no equivalen a un límite deslizante exacto y puede haber ráfagas en sus bordes. Las respuestas generales 429 indican Retry-After. Los presupuestos persisten entre procesos y dispositivos; la caché local solo evita repetir la limpieza de contadores vencidos, no decide el límite.

El registro público conserva su protección de cinco intentos por red/15 minutos. Para una evaluación con muchos agentes detrás del mismo proxy deben prepararse cuentas ficticias previamente; no se declara viable un registro masivo desde una IP. Los límites anteriores no se elevan automáticamente para aprobar una carga.

El middleware limita el cuerpo antes de procesarlo: JSON hasta 1 MB; multipart hasta 10 MB más 64 KB de estructura. Continúan el límite de Nginx, el manejador acotado de archivos, validación de formato, cuota, permisos y bloqueo de producción sin ClamAV. No se habilitan CORS abiertos, bypass de CSRF ni acceso público a documentos.

## Migración y compatibilidad

Migración nueva: `activities.0013_event_creation_idempotency`. Añade a Event una clave UUID opcional única y una huella de 64 caracteres. No elimina registros ni modifica las convocatorias existentes; las anteriores mantienen clave nula. La unicidad crea el índice necesario para la idempotencia, no un índice redundante de búsqueda general.

También se creó `volunteers.0005_catalog_revision`, que añade revisión inicial cero a habilidades, profesiones y tipos documentales sin borrar su contenido. Ambas migraciones se aplicaron únicamente a PostgreSQL temporal. Antes de publicar una versión aprobada: respaldo verificado, revisión del plan, aplicación supervisada de la migración y activación del código conforme al [manual de despliegue](DESPLIEGUE_PRO12.md). No activar este código sobre un esquema sin 0013 y 0005.

El frontend conserva la clave por intento en sessionStorage, sin guardar el contenido del formulario, y la elimina al recibir éxito. Si el navegador no permite ese almacenamiento, se conserva durante la vida del formulario. Los clientes antiguos sin Idempotency-Key siguen siendo compatibles, pero sus nuevas creaciones no tienen protección de reenvío por clave: deben actualizarse para usarla. Dos intentos con claves diferentes representan dos creaciones, no se deduplican por similitud del texto.

## Pruebas de concurrencia y regresión

Se ejecutaron 429 pruebas backend sobre PostgreSQL local aislado, sin omisiones; `check` y `makemigrations --check --dry-run` también pasaron. De esas pruebas, cinco verifican que el hash no retenga el pool, que se conserven transacciones atómicas y manuales y que un cambio concurrente de contraseña no autentique datos antiguos. Las 15 pruebas del módulo EVA3 incluyen creación idempotente con un requisito de catálogo real, edición de catálogos y consultas acotadas de finalización. Las 86 pruebas frontend y su compilación también pasaron. Los conteos y resultados de esta preparación están en [la evidencia EVA3](evidencias/eva3-concurrencia/resultados.json); no se reescriben los resultados históricos de otras versiones.

| Escenario requerido | Cobertura |
|---|---|
| Mismo correo simultáneo | Dos clientes y conexiones: una cuenta, perfil, correo y auditoría; 201/409. |
| Último cupo | Prueba PostgreSQL existente de dos confirmaciones manuales: un titular y una espera. |
| Invitaciones duplicadas | Dos creaciones de seguimiento: un contacto y un evento de creación. |
| Titular/respaldo simultáneo | Una participación y una auditoría; la segunda operación recibe 409. |
| Cancelar y confirmar | Solo una revisión se confirma; estado final consistente y capacidad respetada. |
| Aprobar/rechazar documento | Solo una decisión y una auditoría; la decisión anterior no se sobrescribe. |
| Repetir escritura | Postulación repetida no duplica; creación con la misma clave devuelve el mismo evento, incluso simultáneamente. |
| Estados manuales/automáticos | Una finalización y una transición, aunque ambos procesos coincidan. |
| Matching paralelo | Mismo ranking sin crear contactos ni participaciones. |
| Roles simultáneos | Coordinación obtiene candidatos y voluntario recibe 403 sin resultados privados. |
| Configuración simultánea | Una revisión y un historial; la otra actualización recibe 409. Los catálogos también rechazan la edición de una revisión obsoleta. |
| Fallos externos | Storage falla con 503 mientras matching responde 200; ningún documento se registra. También se mantienen las pruebas de fallo de Geoapify, privacidad y timeouts de Storage. |

Estas pruebas usan transacciones independientes y verifican el estado final, no solo los códigos HTTP. Las pruebas de servicios externos usan dobles controlados: no se enviaron correos, WhatsApp, direcciones ni archivos a proveedores durante esta ejecución.

## Ejecutar pruebas y carga de forma segura

Requisitos: entorno Python del proyecto con sus dependencias existentes y PostgreSQL 17 instalado. Se usa una herramienta HTTP de la biblioteca estándar, equivalente para estos escenarios; no se añadió Locust ni dependencias de aplicación.

Desde la raíz del proyecto, en PowerShell:

```powershell
.venv\Scripts\python.exe scripts/eva3/run-isolated.py --tests-only
.venv\Scripts\python.exe scripts/eva3/run-isolated.py --levels 5 10 25 50 100 --seconds 15
npm --prefix frontend test
npm --prefix frontend run build
```

En Linux usa el Python del entorno y, si corresponde, `--pg-bin /usr/lib/postgresql/17/bin`. `initdb` se ejecuta como usuario sin privilegios root. No ejecutar estos comandos dentro del servidor del curso: requieren recursos y solo se autorizaron en un computador de pruebas.

El ejecutor no acepta URL de destino ni lee entornos privados. Crea PostgreSQL en un puerto loopback libre, una base nueva `eva3_isolated`, cuentas `example.org` y un servidor Django temporal con almacenamiento local y correo en memoria. Al terminar detiene ambos procesos, incluso si falla una comprobación. Los directorios de ensayo quedan en `backups/eva3-load-*` para revisión; la contraseña temporal de la fixture se retira al cerrar.

Cada usuario tiene sus cookies y token CSRF, inicia sesión por HTTP y actúa con su rol. Voluntarios postulan y consultan disponibilidad/participaciones; solicitantes crean solicitudes idempotentes y consultan su seguimiento; secretaría consulta matching, crea contactos y confirma postulaciones; administración consulta usuarios y actualiza configuración con revisión. Hay una sola plaza titular para comprobar la sobreasignación. No se abre WhatsApp ni se llaman servicios de mapas externos.

Cada nivel tiene un inicio gradual de dos segundos en autenticación y acciones y una pausa de 0,5–1,5 segundos entre ciclos. La autenticación se registra aparte; los tiempos de carga no incluyen el inicio de sesión. Se registran peticiones/s, media, P95, P99, estados HTTP, conflictos esperados, errores inesperados, métricas por rol y consistencia ORM posterior. La salud HTTP y una lectura de sesión que requiere el contador PostgreSQL se vuelven a comprobar después de cada nivel, verificando también que el pool vuelva a atender solicitudes.

Por defecto, los niveles comparten los datos ficticios y conservan sus cambios, pero reinician **solo los contadores de frecuencia de la base efímera** para compararlos con presupuesto inicial equivalente. Para comprobar límites acumulados:

```powershell
.venv\Scripts\python.exe scripts/eva3/run-isolated.py --levels 5 10 25 50 100 --seconds 15 --shared-budgets
```

Para una prueba más larga se admite `--seconds 300`. A esa intensidad podrán aparecer 429 legítimos; se registran, no se ignoran ni se reintentan. La herramienta termina con error si hay fallos inesperados o inconsistencias. Un 409 solo se clasifica como esperado en las operaciones expresamente diseñadas para competir o repetir; no se descartan todos los conflictos indiscriminadamente.

## Resultados y límites de interpretación

Serie final con todos los usuarios autenticados y presupuestos iniciales independientes:

| Usuarios | Peticiones/s | Media ms | P95 ms | P99 ms | Errores inesperados | Conflictos 409 esperados |
|---|---|---|---|---|---|---|
| 5 | 9.546 | 10.698 | 24.51 | 28.888 | 0 | 0 |
| 10 | 18.856 | 10.258 | 23.427 | 26.17 | 0 | 2 |
| 25 | 45.996 | 13.225 | 28.264 | 44.544 | 0 | 3 |
| 50 | 89.88 | 30.35 | 88.764 | 112.817 | 0 | 9 |
| 100 | 120.085 | 280.197 | 535.382 | 617.135 | 0 | 47 |

En todos los niveles: cero duplicados, cero sobreasignaciones y recuperación de salud y lectura PostgreSQL con HTTP 200. Las distribuciones HTTP y la proporción no-2xx, que incluye los 409, están en la evidencia JSON.

Antes de liberar el pool durante el hash, una repetición idéntica del ejecutor admitió 94 de 100 usuarios y devolvió seis 503 durante la autenticación. Después entraron los 100, sin 503 de acceso. Son dos observaciones locales; no demuestran capacidad sostenida ni sustituyen el ensayo Linux/hosting. Se conserva el diagnóstico anterior.


La evidencia incluye la serie final con presupuestos independientes y la serie anterior con contadores acumulados. En la segunda hubo 23 respuestas 429 en el nivel de 50 usuarios: no se modificaron los límites para ocultarlas. También se conserva el resumen del primer ensayo del ejecutor: usaba una URL de administración sin seleccionar portal, que produjo 403; esa ruta se corrigió. En su ráfaga de 100 hubo seis errores de transporte. No se atribuyen a una causa del servidor sin una reproducción equivalente en Gunicorn.

La serie final duró 15 segundos por nivel y utilizó el servidor de desarrollo local de Django, con PostgreSQL local y los cuatro roles. No reproduce TLS, proxy, latencia de Supabase, transferencias de archivos ni antivirus concurrente. No constituye una prueba prolongada, un ensayo de todos los servicios externos ni una garantía de capacidad para 100 usuarios en el hosting académico.

Se comparó la finalización automática de Git HEAD (`c3dc030`) con la propuesta sobre PostgreSQL efímero: 20 eventos pasaron de 63 a 6 consultas, y 100 eventos de 303 a 6, incluyendo BEGIN/COMMIT. Se verificó una transición y auditoría por evento en ambos casos. Los tiempos se midieron solo alrededor de la finalización; no son latencias de producción. Véase la [evidencia del benchmark](evidencias/eva3-concurrencia/benchmark-finalizacion.json). No existe una comparación equivalente de toda la web, por lo que no se declara un porcentaje de mejora general. También se comprobó que la transferencia documental ocurre fuera de la transacción y que las pruebas de equivalencia/consultas acotadas del matching siguen pasando. El contador general añade una consulta atómica por petición y este coste debe considerarse al medir el servidor real.

Para repetir esta comparación local, mientras HEAD corresponda a la versión de referencia:

```powershell
.venv\Scripts\python.exe scripts/eva3/run-isolated.py --benchmark-finalization
```

El benchmark extrae únicamente la función de finalización de Git HEAD y compara su ejecución con el archivo de trabajo actual. Registra el commit de referencia; después de un commit nuevo la referencia cambiará. No compara versiones descargadas ni ejecuta código de servicios externos.

Para ejecutar una ráfaga local sin inicio gradual se admite `--burst`. No se ocultan fallos de acceso: se registra el número de usuarios autenticados y el ejecutor devuelve error si no entraron todos. Nunca repetir esta ráfaga en el servidor académico sin autorización.

## Infraestructura y pendientes de evaluación

Se conservaron la configuración y las credenciales. La plantilla de Gunicorn usa un worker y cuatro threads, timeout de 30 segundos; el pool de Django es de 1–4 conexiones **por proceso**, con espera y conexión de hasta diez segundos. Nginx tiene lectura de proxy de 35 segundos. No se aumentaron workers ni conexiones sin comprobar recursos. No se introdujo un despliegue de funciones ni otro proveedor.

Antes de un ensayo autorizado en infraestructura equivalente al hosting hay que medir CPU, RAM, versiones efectivas, límites de conexiones del proyecto Supabase y recursos utilizados por ClamAV. Verificar configuración efectiva con el responsable del curso y reservar margen para administración, correo, Storage y PostgreSQL. Multiplicar procesos también multiplica pools: no modificar uno sin revisar el otro.

Gmail, Storage y geocodificación siguen siendo servicios síncronos con timeouts y controles específicos. Nominatim y Geoapify conservan sus puertas compartidas y presupuestos de proveedor; la carga no los amplía. El fallo de una transferencia no deja un documento aprobado. Una interrupción del proceso o un fallo al retirar un objeto después de un rollback puede dejar un objeto privado sin referencia: requiere conciliación operativa; no se agregó una cola ni un trabajo automático que aparente resolverlo.

Las direcciones de cliente visibles a Django dependen del proxy. Se conserva REMOTE_ADDR y no se aceptan X-Forwarded-For arbitrarios. Los límites anónimos pueden ser compartidos por usuarios detrás del mismo proxy; las cuentas autenticadas tienen presupuestos individuales. Si se requiere registro masivo durante EVA3 debe acordarse un procedimiento de alta, no desactivar el control.

Para la evaluación: preparar cuentas ficticias por agente y rol, repartir operaciones, respetar Retry-After, recargar revisiones ante 409 y comprobar el estado ante timeout antes de reenviar. Confirmar manualmente un envío de WhatsApp solo cuando realmente se realizó. Las pruebas de estrés contra producción, el servidor del profesor o Supabase compartido siguen sin estar autorizadas.

Los documentos de entrega y el ZIP de la versión firmable no se regeneran como si estos cambios ya estuvieran publicados. Tras la revisión del usuario quedarán pendientes commit, CI, respaldo, migración y publicación supervisada, y posteriormente actualizar las evidencias de la nueva versión.

El smoke test de Gunicorn queda pendiente de Linux/CI: el ejecutor existente lo rechaza expresamente en Windows. No se hicieron commits ni se ejecutó CI remoto para saltar la revisión solicitada.

## Archivos de la propuesta

- Backend: `accounts/api_protection.py`, `accounts/models.py`, `accounts/backends.py`, `accounts/views.py`, `accounts/requesters.py`, `accounts/workspaces.py`, `config/settings.py`, `documents/views.py`, `activities/services.py`, `activities/models.py` y `volunteers/models.py`.
- Migraciones: `activities/migrations/0013_event_creation_idempotency.py` y `volunteers/migrations/0005_catalog_revision.py`.
- Pruebas: `accounts/test_api_protection.py`, `accounts/test_password_connections.py`, `accounts/test_development_origins.py`, `activities/test_eva3_concurrency.py` y `frontend/src/api.test.js`.
- Frontend: `api.js`, `accounts/Workspace.jsx`, `activities/Operations.jsx`, `activities/Participation.jsx` y `activities/Contacts.jsx`.
- Herramientas: `scripts/eva3/run-isolated.py`, `fixtures.py`, `http_load.py` y `benchmark_finalization.py`.
- Documentación/evidencia: esta guía, `docs/README.md`, `docs/evidencias/eva3-concurrencia/` y `.gitattributes` para conservar los bytes de sus hashes.

La modificación previa de `.gitignore` pertenece al usuario y no se incluyó ni revirtió. No se modificó ningún archivo de credenciales o entorno privado.
