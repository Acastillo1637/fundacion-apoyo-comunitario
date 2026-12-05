# Hosting, despliegue y recuperación

Destino vigente: servidor Debian 12 del curso con Nginx, Gunicorn y systemd, publicado por HTTPS. PostgreSQL y Storage permanecen en Supabase. La sección «Servidor del curso EVA 3» registra la instalación real; las secciones Vercel describen alternativas históricas, no pendientes de esta entrega.

## Requisitos que debe confirmar el proveedor

- Python 3.13 persistente con WSGI, entorno virtual, instalación de `backend/requirements.production.lock`, comandos administrativos y acceso a logs por SSH o un procedimiento administrado equivalente.
- Frontend compilado y estáticos Django bajo el mismo dominio HTTPS; `/api/`, `/accounts/` y `/admin/` dirigidos al backend. Alojar solamente HTML/PHP no cubre estas necesidades.
- Conexiones salientes hacia Supabase por TLS, Geoapify y SMTP seguro; dominio, certificado y configuración del proxy.
- Documentos privados en almacenamiento persistente fuera de la web, con copia externa. Compartir PostgreSQL no comparte archivos: deben trasladarse y verificarse por separado.
- ClamAV interno con firmas actualizadas o capacidad de instalarlo. No exponer el puerto 3310 a internet. Las cargas fallan de forma cerrada cuando no puede analizarse un archivo.
- Recursos para aplicación y antivirus. ClamAV recomienda al menos 3 GiB de RAM en Linux con sus firmas estándar, más los recursos de las otras aplicaciones. [Requisitos oficiales](https://docs.clamav.net/).

Un VPS con administración permite instalar esta arquitectura. Un hosting compartido solo sirve si el proveedor confirma todas las capacidades; tener cPanel o SSL por sí solo no lo demuestra. No se afirma compatible un plan sin revisarlo.

## Paquete para subir

Desde un checkout limpio, con dependencias locales instaladas:

```powershell
.venv\Scripts\python.exe scripts/build-release.py
```

Genera `backups/releases/fundacion-COMMIT.zip` y `.zip.sha256`. Compila React y recopila estáticos con configuración temporal aislada, sin consultar Supabase. Incluye backend, frontend compilado, estáticos, dependencias fijadas, scripts, plantillas, documentación y `RELEASE_MANIFEST.json` con hashes.

Excluye `.env.shared`, archivos `.env` reales, base SQLite, backups, documentos privados, claves/certificados locales, entorno virtual y `node_modules`. Las dependencias Python se instalan en Linux destino. No reemplaza un ZIP existente del mismo commit. El paquete no es una copia de seguridad de datos.

## Configuración privada

Copiar `.env.example` a `/etc/fundacion/backend.env`, propiedad del usuario del servicio y modo `600`, fuera de la web. Completar dominio/hosts HTTPS, conexión Supabase/TLS, SMTP, remitente autorizado, ruta privada, ClamAV y texto de conservación aprobado.

**Si conservas la base actual, conserva también su `DJANGO_SECRET_KEY` privada.** Cambiarla sin un procedimiento de rotación afecta firmas/sesiones y puede afectar secretos 2FA cifrados. No generar otra simplemente por pasar al hosting; no enviarla por chat o Git.

SMTP/587: `EMAIL_USE_TLS=true`, `EMAIL_USE_SSL=false`. TLS implícito/465: invertir los valores. No activar ambos. El proveedor debe autorizar `DEFAULT_FROM_EMAIL` y entregar los registros SPF/DKIM/DMARC correspondientes. No se inventaron registros DNS ni credenciales. [Configuración Django](https://docs.djangoproject.com/en/5.2/ref/settings/#email-use-tls).

## Instalación de referencia

Verificar el SHA-256 del ZIP antes de extraerlo en el directorio de instalación. Crear usuario de servicio y directorio privado persistente con permisos exclusivos, fuera del árbol público y de las carpetas reemplazadas al actualizar. Conservar la instalación anterior y sus datos hasta comprobar la nueva.

Ejemplo, ajustando rutas al plan real y ejecutando comandos Django como usuario `fundacion`:

```bash
python3.13 -m venv /srv/fundacion/.venv
/srv/fundacion/.venv/bin/pip install -r /srv/fundacion/backend/requirements.production.lock
cd /srv/fundacion
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env check --deploy
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env preflight_production
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env migrate --plan
```

El wrapper lee exclusivamente variables admitidas, rechaza duplicados y no evalúa expresiones de shell. No realiza acciones implícitas. Antes de aplicar migraciones, generar/verificar respaldo de base y documentos según [el procedimiento de recuperación](#respaldo-y-recuperación-en-windows), revisar el plan y ejecutar `migrate` explícitamente con el mismo wrapper. No importar ni sobrescribir las tablas de Supabase. `setup_roles` solo se ejecuta explícitamente si la instalación lo necesita; no recrear cuentas existentes.

El ZIP trae estáticos; se pueden regenerar con `collectstatic --noinput` mediante el wrapper. Con servicios configurados:

```bash
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env preflight_production --services
```

El diagnóstico JSON devuelve código distinto de cero ante bloqueos: configuración, modo producción, frontend, estáticos, directorio privado, CA configurada, conexión PostgreSQL, migraciones pendientes, handshake/autenticación SMTP y respuesta PONG de ClamAV. `--strict` considera también los avisos como bloqueos. Ejecutarlo con la identidad real del servicio. No imprime claves, modifica datos, crea archivos de prueba ni envía correos. El éxito no acredita entrega SMTP, DNS, certificado público, firmas del antivirus o restauración de copias.

Adaptar `deploy/fundacion.service.example` y `deploy/nginx.conf.example` a dominio, rutas y certificados reales. Revisar conflictos con otros sitios por `default_server`. La plantilla rechaza hosts HTTP inesperados, no expone documentos privados, da 404 a assets inexistentes y diferencia caché larga de assets con hash frente a `index.html`. CI comprueba sintaxis con certificados ficticios descartables; nunca usarlos en producción.

Validar `nginx -t` antes de habilitar la configuración. Gunicorn escucha localhost; ClamAV debe ser interno. Dominio, certificado, firewall, credenciales y límites se verifican en el hosting real. No usar `runserver` ni Vite como servidores públicos.

## Comprobación final en destino

1. `/api/health/live/` y `/api/health/ready/` por HTTPS.
2. Login/logout, roles, CSRF y recuperación de contraseña con entrega real a una cuenta autorizada.
3. Carga analizada y descarga privada; rechazo desde otro usuario y sin sesión. Verificar archivos existentes trasladados.
4. Matching, mapa, ubicación y enlaces WhatsApp con datos de prueba; abrir un enlace no significa enviar un mensaje.
5. Copia externa verificada, restauración en destino separado y supervisión de espacio, servicio, SMTP y antivirus.

La lista anterior describe verificaciones generales. Para el resultado real del servidor del curso, correo, CA, política y respaldos, consultar los registros del 04-12-2026 más abajo. No interpretar las alternativas históricas como bloqueos vigentes.

Fuentes consultadas el 21-11-2026: [despliegue Django 5.2](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [SMTP Django](https://docs.djangoproject.com/en/5.2/ref/settings/#email-use-ssl) y [ClamAV](https://docs.clamav.net/).

Validación de la preparación inicial (commit `f7aa5c9`): 326 pruebas backend satisfactorias en PostgreSQL aislado, sin omisiones; once corresponden al diagnóstico, configuración y empaquetado. Django check y detección de migraciones sin cambios pendientes. Las pruebas de servicios usan dobles de prueba: no acreditan un proveedor SMTP, antivirus o hosting real. Consultar [validación vigente](VALIDACION_SEGURIDAD_PRO12.md).

## Respaldo y recuperación en Windows

Requiere clientes PostgreSQL 17 compatibles en PATH. El respaldo es un dump del esquema `public`; no incluye las tablas internas de Supabase ni autenticación de otro producto.

```powershell
./scripts/backup-database.ps1 -SharedDevelopment -OutputDirectory 'D:/respaldo-privado' -PrivateDocumentsPath 'D:/ruta/privada/documentos'
```

No reutilizar la ruta de ejemplo sin sustituirla. Se genera dump custom, ZIP opcional de documentos y manifiesto SHA-256. No subirlos a GitHub: contienen datos personales. Verificar los hashes y guardar una copia cifrada fuera del servidor. La periodicidad, retención, RPO/RTO y responsables operativos aún deben aprobarse; no existe una tarea programada de respaldo instalada.

Para recuperación, crear una **base nueva vacía** y configurar por separado `RESTORE_POSTGRES_HOST`, `RESTORE_POSTGRES_PORT`, `RESTORE_POSTGRES_DB`, `RESTORE_POSTGRES_USER`, `RESTORE_POSTGRES_PASSWORD`, `RESTORE_POSTGRES_SSLMODE` y, si corresponde, `RESTORE_POSTGRES_SSLROOTCERT`. No apuntar a la base activa:

```powershell
./scripts/restore-empty-database.ps1 -BackupFile 'D:/respaldo-privado/database-FECHA.dump' -ConfirmEmptyTarget
```

Se rechazan destinos con tablas. La restauración es transaccional, sin `--clean`, sin borrar el esquema `public` y sin sobrescribir propietarios. Restaurar el ZIP de documentos en un directorio privado nuevo, verificar hashes y rutas, permisos, migraciones, conteos y una descarga autorizada. Cambiar el destino de la aplicación solo después de esa revisión; conservar la base anterior como recuperación. No revertir migraciones con pérdida de datos para deshacer un despliegue.

La prueba local realizada restauró 49 tablas con contenido idéntico y un archivo ficticio idéntico; rechazó una segunda restauración sobre el destino poblado. No se restauraron ni borraron datos en Supabase.

## Salud, observabilidad y continuidad

`/api/health/live/` comprueba proceso; `/api/health/ready/` comprueba PostgreSQL. Respuestas mínimas y sin secretos. Con HTTPS obligatorio, el monitor debe usar HTTPS o una cabecera del proxy confiable. Alertar por 503, errores 5xx, latencias, conexiones, almacenamiento, antivirus y fallos SMTP. No registrar contraseñas, tokens, cuerpos de formularios ni documentos en logs.

Los historiales guardan cambios administrativos, asignaciones, contactos y privacidad. Las notificaciones son internas: no equivalen a correo entregado ni WhatsApp leído. Preservar la clave Django durante despliegues regulares; rotarla requiere un procedimiento separado porque afecta sesiones y firmas.

## Alternativa anterior con servidor Linux

Arquitectura preparada el 28-11-2026, sustituida por la [opción Vercel y Supabase](#vercel-y-supabase-sin-servidor-adicional) el 29-11-2026. Esta sección se conserva para despliegues tradicionales; no es la opción elegida actualmente:

| Servicio | Responsabilidad |
|---|---|
| Vercel | Compilar React/Vite, servir la web por HTTPS y reenviar rutas de Django |
| Servidor Linux | Django/Gunicorn, Nginx, ClamAV, documentos privados persistentes y copias |
| Supabase | PostgreSQL definitivo; no se usa Supabase Auth |

El backend actual utiliza almacenamiento en disco privado y análisis mediante ClamAV. No está adaptado al disco efímero de funciones de Vercel. Alojar Django allí requeriría cambiar almacenamiento y análisis; no es la ruta preparada en este repositorio. No se ha contratado ni activado ningún servicio.

### Preparar el backend

Usar un servidor Linux con procesos persistentes, acceso para configurar Nginx/systemd, disco persistente y memoria suficiente para Django y ClamAV. ClamAV recomienda alrededor de 4 GB para su contenedor; no asumir que un plan mínimo compartido o gratuito lo soporta. La selección del proveedor/plan y cualquier gasto requieren autorización. Los archivos existentes `deploy/fundacion.service.example` y `deploy/nginx.conf.example` preparan esta instalación; las instrucciones de producción y respaldo de este documento siguen vigentes.

1. Asignar un nombre HTTPS al servidor, por ejemplo `api.tu-dominio.cl` (ejemplo, no dominio configurado). Instalar dependencias del lock de producción y ClamAV, manteniendo Gunicorn en `127.0.0.1:8000` y el antivirus fuera de internet.
2. Completar `/etc/fundacion/backend.env` desde `.env.example`, con permisos 600. Conservar la clave Django y la conexión Supabase existentes. Configurar correo real, antivirus, directorio privado y política de conservación aprobada. No copiar `.env.shared` al directorio público.
3. Configurar `PUBLIC_APP_URL=https://TU-PROYECTO.vercel.app` con la URL real estable del frontend. Añadir ese origen completo a `DJANGO_CSRF_TRUSTED_ORIGINS`; `DJANGO_ALLOWED_HOSTS` debe incluir los hosts reales de Django y del frontend autorizado, sin esquema ni comodines. `DJANGO_DEBUG=false` y `DJANGO_TRUST_PROXY=true` solo detrás de nuestro Nginx con Gunicorn no expuesto.
4. Aplicar Nginx con dominio/certificado reales. `/api/`, `/accounts/`, `/admin/` y `/static/` deben conservar sus prefijos. En este esquema Vercel sirve React: sustituir el último `location / { try_files $uri /index.html; }` de la plantilla por `location / { return 404; }` y retirar los bloques de `/assets/`, `/index.html` y `root` del frontend. Mantener `/static/` para Django. Nunca exponer `PRIVATE_DOCUMENT_ROOT` mediante Nginx.
5. Ejecutar `check --deploy`, revisar migraciones con respaldo, ejecutar `collectstatic` y arrancar el servicio según esta guía. Comprobar salud y conexiones de SMTP/ClamAV antes de permitir cargas reales. No se ejecutan migraciones desde el build de Vercel.

### Importar el frontend en Vercel

1. En Vercel, importar el repositorio privado `fundacion-apoyo-comunitario` desde GitHub con acceso solo al repositorio necesario.
2. Mantener **Root Directory en la raíz del repositorio**, no `frontend`. `vercel.mjs` configura Vite, `npm --prefix frontend ci`, el build y la salida `frontend/dist`.
3. Crear **BACKEND_ORIGIN** con el origen HTTPS real del backend, sin ruta, usuario ni contraseña: `https://api.tu-dominio.cl`. No es un secreto de base de datos. La configuración rechaza un origen ausente, HTTP, localhost, credenciales o parámetros.
4. No cargar claves Supabase, contraseñas PostgreSQL, `DJANGO_SECRET_KEY`, SMTP ni Geoapify en Vercel. Esos valores pertenecen al servidor Django. No crear variables `VITE_` con secretos.
5. Desplegar y configurar en Django la URL estable resultante como se indicó arriba. Si se usa dominio propio, añadirlo explícitamente y actualizar `PUBLIC_APP_URL`. No autorizar todos los dominios `*.vercel.app` ni conectar previews no confiables con datos reales.

Las reescrituras reservan `/api/`, `/accounts/`, `/admin/` y `/static/` para Django antes del fallback de React. Las llamadas siguen siendo del mismo origen en el navegador: no se incorpora CORS permisivo ni se cambian autenticación y cookies. No se habilita caché de CDN para la API. `.vercelignore` excluye entornos, respaldos, claves y archivos locales; no subir archivos privados por CLI.

### Comprobar la publicación

Verificar desde la URL de Vercel: salud de API, registro, login/logout, CSRF, recuperación real, navegación directa y F5, matching/mapa, carga y descarga autorizada de documentos, historial y apertura manual de WhatsApp. Verificar que una persona sin permisos no obtiene documentos ni datos administrativos. Confirmar que las cookies seguras quedan en el dominio de la web y que las respuestas privadas no se cachean. Si hay redirecciones al dominio del backend o errores de origen/cookies, corregir proxy y hosts; no desactivar CSRF.

Preparado y probado localmente: generación de rutas, rechazo de orígenes inválidos, pruebas frontend y build. La cuenta Vercel, el servidor, DNS, certificados y servicios reales aún no están configurados desde este chat, por lo que no se declara publicación realizada ni prueba integral de estos proxies.

Referencias: [Vite en Vercel](https://vercel.com/docs/frameworks/frontend/vite), [configuración programática](https://vercel.com/docs/project-configuration/vercel-ts), [reescrituras externas](https://vercel.com/docs/routing/rewrites), [runtime y disco de funciones](https://vercel.com/docs/functions/runtimes), [requisitos de ClamAV](https://docs.clamav.net/manual/Installing/Docker.html).

## Vercel y Supabase sin servidor adicional

Decisión vigente del 29-11-2026: conservar Django y sus usuarios/permisos; React y Django se publican en dos proyectos Vercel del mismo repositorio. Supabase mantiene PostgreSQL y añade un bucket privado. No se usa Supabase Auth, Oracle, Render ni un nuevo proveedor antivirus. No se contrata un servicio de pago.

**Límite aceptado:** el usuario indicó mantener solo Vercel/Supabase y no quitar el bloqueo de seguridad. Por eso la carga de nuevos documentos en Vercel devuelve 503 antes de validar/almacenar y la web muestra el motivo con el formulario deshabilitado. Se conserva historial, descarga autorizada de originales con `scan_status=clean` y revisión/eligibilidad existentes. No se promueve un archivo `not_scanned` a limpio por copiarlo a Storage. No se declara que todas las funciones estén disponibles con este despliegue.

Las funciones Hobby aceptan normalmente solicitudes de hasta 4,5 MB y tienen 2 GB de memoria; la carga existente de hasta 10 MB no se habilita mediante una subida directa sin validación. Para recuperarla haría falta una carga privada por partes con validación final y una solución real de antivirus. El parser de PDF/imágenes no reemplaza el antivirus. No se desactiva este requisito ni se aparenta un análisis.

### Proyecto Django en Vercel

1. Importar el repositorio privado desde GitHub en un proyecto nuevo, por ejemplo `fundacion-backend`, con **Root Directory = `backend`**. No contratar Pro ni activar extras.
2. `backend/vercel.json` selecciona Django, instala `requirements.lock` y limita la función WSGI a 60 segundos. Python 3.13 se declara en `.python-version`. La integración Django de Vercel detecta `manage.py`, WSGI y recopila estáticos automáticamente. No se ejecutan migraciones durante el build.
3. Cargar las variables privadas de `.env.example` en este proyecto: misma clave Django existente, PostgreSQL de Supabase con pooler transaccional 6543 y TLS, `DEPLOYMENT_TARGET=vercel`, `DOCUMENT_STORAGE_BACKEND=supabase` y credenciales Storage. No configurar estas variables en React.
4. Usar la URL definitiva de React como `PUBLIC_APP_URL` y origen CSRF explícito. Incluir en `DJANGO_ALLOWED_HOSTS` los hosts reales del backend y frontend, sin comodines. Mantener DEBUG falso, cookies seguras y HTTPS detrás del proxy confiable. Los secretos nunca llevan prefijo `VITE_`.
5. No configurar un `CLAMAV_HOST` ficticio para pasar comprobaciones. El preflight conserva el error de antivirus como bloqueo real de producción completa. Recuperación/cambio de correo y MFA también requieren SMTP seguro y entrega real comprobada; Vercel y PostgreSQL no sustituyen ese servicio.

### Bucket privado de Supabase

Crear un bucket **privado**, nuevo, llamado `volunteer-documents`, admitiendo PDF/PNG/JPEG con límite de 10 MB. No marcarlo público ni añadir políticas de lectura/escritura para `anon` o clientes de navegador. Revisar también políticas generales de Storage que pudieran afectar todos los buckets. La aplicación conserva la autenticación Django y solo su backend accede con la clave legacy `service_role` (API settings). No pegar esa clave en chat ni versionarla. Configurar `SUPABASE_URL`, `SUPABASE_PRIVATE_BUCKET` y `SUPABASE_SERVICE_ROLE_KEY` solo en Django.

Cada operación comprueba que el bucket esté marcado privado. Se usan claves UUID, HTTPS, solicitudes sin redirecciones, límites de lectura y subidas sin sobrescritura. Las descargas pasan por los permisos de Django, sin URL pública ni URL firmada devuelta al cliente. La verificación de bucket no reemplaza revisar RLS y comprobar que un cliente anónimo no puede descargar un objeto conocido.

### Conservar los documentos actuales

Compartir PostgreSQL no copia archivos locales. Antes de cambiar el backend que atiende a los usuarios, respaldar DB y documentos y ejecutar desde un equipo que tenga **todos los originales privados**:

```powershell
# Archivo privado de producción completo y válido; no es .env.shared.
.venv/Scripts/python.exe scripts/production-manage.py --env-file RUTA_PRIVADA/backend.env copy_documents_to_supabase --source-dir RUTA_PRIVADA/documentos
# Tras revisar la simulación, copia explícita:
.venv/Scripts/python.exe scripts/production-manage.py --env-file RUTA_PRIVADA/backend.env copy_documents_to_supabase --source-dir RUTA_PRIVADA/documentos --apply
```

La simulación no conecta a Storage. La copia comprueba tamaño y SHA-256, verifica la copia remota, no modifica filas, estados, usuarios o permisos y no borra originales. Admite reanudación si el destino existente coincide; rechaza diferencias. Si faltan originales en ese equipo, detenerse y recuperarlos del respaldo o equipo correspondiente. No se ejecutó esta copia sobre datos reales desde el chat. Conservar también respaldos de Storage: un dump de PostgreSQL no contiene los objetos. El procedimiento automático de respaldo local no respalda por sí solo el bucket remoto.

### Proyecto React en Vercel

Importar el mismo repositorio como segundo proyecto, manteniendo **Root Directory en la raíz**. Configurar solo `BACKEND_ORIGIN=https://URL-REAL-DEL-PROYECTO-DJANGO.vercel.app`. `vercel.mjs` compila React y dirige `/api/`, `/accounts/`, `/admin/` y `/static/` al proyecto Django antes del fallback SPA. No se cambia el cliente API ni se abre CORS. No conectar previews arbitrarias a la base real ni autorizar `*.vercel.app` en CSRF.

### Gratuidad y pruebas pendientes

Hobby y Supabase Free tienen cuotas y condiciones; el código no puede garantizar gratuidad ilimitada ni disponibilidad continua. Supabase Free incluye 500 MB de base y 1 GB de Storage; monitorizar uso y no activar facturación/Pro. Vercel limita Hobby a uso personal/no comercial según sus condiciones; la demostración académica y el uso institucional deben evaluarse según el uso real, no por el nombre del proyecto.

La adaptación conserva matching, disponibilidad, cupos, mapas, WhatsApp manual, auditoría, roles, sesiones, CSRF y validación documental. Se comprueban con pruebas aisladas. Faltan credenciales/configuración de ambos proyectos, bucket y RLS reales, copia verificada de originales, pruebas de cookies/rutas y servicios en la URL publicada. Las cargas bloqueadas y el correo sin configurar impiden declarar finalizada la publicación completa. No se redujeron esos controles para aparentar un despliegue terminado.

Fuentes oficiales consultadas: [Django en Vercel](https://vercel.com/docs/frameworks/full-stack/django), [límites de funciones](https://vercel.com/docs/functions/limitations), [Hobby](https://vercel.com/docs/plans/hobby), [condiciones](https://vercel.com/legal/terms), [precios Supabase](https://supabase.com/pricing) y [control de acceso de Storage](https://supabase.com/docs/guides/storage/security/access-control).

## Servidor del curso EVA 3

Decisión vigente desde el 04-12-2026: usar el servidor Debian 12 del grupo, mediante Guacamole, en lugar de Vercel/Oracle. React compilado y Django comparten `https://apoyo-comunitario.alumnos.itlopez.com`. Supabase sigue siendo PostgreSQL; no se migra la base sin una instrucción adicional. No versionar credenciales de Guacamole, root, Supabase o correo.

La infraestructura termina HTTPS fuera de la máquina y reenvía al puerto 80. La plantilla `deploy/nginx-course.conf.example` es específica de esa topología: no instala certificados ni redirige 80 a 443 dentro de la máquina, lo que provocaría un bucle. Se observó el proxy de entrada `10.10.60.4`; confirmar esta IP si cambia la infraestructura. Solo ese origen se considera HTTPS; las cabeceras entrantes de otros equipos no se aceptan como prueba de transporte seguro. Se deniega acceso a otros orígenes excepto loopback. Gunicorn escucha en `127.0.0.1:8000`; no se abren SSH, bases de datos ni servicios auxiliares a internet.

Configuración privada local de preparación: `.env.servidor`, excluida de Git, con `DEPLOYMENT_TARGET=server`, DEBUG falso, dominio HTTPS del curso y las credenciales anteriores conservadas. El archivo instalado es `/etc/fundacion/backend.env`, root y permisos 600, fuera de cualquier raíz web. No guardar secretos o documentos sensibles en `/srv/datos`, compartida entre integrantes y con permisos que deben evaluarse por separado. Se mantiene Supabase Storage si ya contiene documentos; no se cambian filas ni se mueven archivos automáticamente.

El servicio de `deploy/fundacion.service.example` ejecuta Django como usuario sin login `fundacion`, con fuente en `/srv/fundacion` y directorio privado separado. Django debe confiar exclusivamente en la cabecera HTTPS que sobrescribe nuestro Nginx. Se conservan sesiones seguras, CSRF, permisos y caché privada.

GitHub Actions prepara el paquete de entrega en pushes a `main`, usando `scripts/build-release.py`: incluye código versionado, frontend compilado y estáticos Django; no incluye secretos, DB ni documentos. El artefacto privado `entrega-servidor-curso` caduca al día. Verificar el SHA-256 y el manifiesto antes de instalarlo. La configuración privada se transfiere por separado y requiere un canal autorizado; nunca introducir un token permanente de GitHub en el servidor para descargar el código.

Antes de publicar la aplicación: comprobar dependencias con la versión Python real de Debian, conexión TLS a Supabase, migraciones solo mediante plan y respaldo, bucket y permisos, correo SMTP real, tratamiento de datos aprobado, Nginx/Gunicorn y salud a través del dominio. El análisis local de archivos puede usar ClamAV gratuito en loopback si hay memoria y firmas disponibles; no equivale a configurar un firewall ni se declara operativo sin comprobarlo. No desactivar controles para dar por terminada la publicación.


### Instalación y comprobaciones del 04-12-2026

Publicación verificada: https://apoyo-comunitario.alumnos.itlopez.com. Versión instalada: `13189fd4d572`, desde el artefacto privado de CI satisfactorio; se comprobaron SHA-256 del paquete y archivos del manifiesto antes de extraerlo. Debian 12 ejecuta Python 3.11.2 con `requirements.production.lock`; `pip check` no detectó incompatibilidades. No había migraciones pendientes y no se modificaron cuentas ni datos existentes.

Nginx, `fundacion.service` y ClamAV quedaron habilitados y activos. El archivo de entorno fue transferido con autorización explícita, sin imprimir sus valores, y permanece propiedad de root con modo 600. El servicio recibe las variables desde systemd. La base y los archivos privados continúan en Supabase; no se copiaron a la carpeta compartida del curso.

Comprobaciones realizadas contra los servicios reales:

- Salud HTTPS: `/api/health/ready/` devolvió 200 y estado `ok`.
- Acceso web con perfiles de solicitante, secretaría, administrador y voluntario; navegación por sus módulos sin errores visibles.
- Matching de la convocatoria de Maipú: 17 candidatos y dos mapas, conservados tras recargar. No se enviaron invitaciones ni se asignaron cupos durante esta comprobación.
- Sesión con respuesta `no-store`, cookie CSRF segura, rechazo 403 de operaciones sin token y de documentos/usuarios administrativos sin autenticación. Los archivos de entorno no se sirven por web.
- ClamAV respondió PONG, aceptó contenido inocuo y bloqueó la cadena de prueba EICAR. Un PNG sintético pasó la validación real de formato y antivirus sin guardarse como documento.

Actualización de correo del 04-12-2026: Gmail SMTP configurado mediante contraseña de aplicación, STARTTLS/587. Autenticación comprobada desde el servidor, solicitud desde la web publicada sin errores y confirmación del titular de recepción y cambio de contraseña satisfactorio. Se conservó una copia privada del entorno anterior; no se cambiaron contraseñas de usuarios durante la configuración. OAuth queda disponible como alternativa, pero no está activado.

Estado actualizado: DATA_RETENTION_NOTICE aprobado y publicado el 04-12-2026; respaldo externo y restauración comprobados con la limitación de cinco documentos ausentes. La ejecución de conservación y los respaldos siguen siendo manuales. PostgreSQL usa TLS con sslmode=verify-full y CA del proyecto instalada; verificación comprobada el 04-12-2026. No se debe presentar el preflight completo como aprobado mientras conserve bloqueos. No extender HSTS/preload a dominios de la institución para silenciar advertencias.

### Cómo llegan los cambios de GitHub al servidor

Un push no cambia el servidor publicado. GitHub Actions valida backend, frontend y configuración; solo cuando las tres tareas terminan satisfactoriamente genera el artefacto privado entrega-servidor-curso del mismo commit. El paquete caduca al día y no contiene secretos ni datos. La instalación sigue siendo manual mediante Guacamole: verificar el paquete/manifiesto, conservar la versión anterior, revisar dependencias y plan de migraciones, actualizar código/compilados y reiniciar fundacion. No sustituir /etc/fundacion/backend.env ni documentos al actualizar.

No hay webhook, runner ni credencial permanente de GitHub instalados en el servidor. No se abrieron puertos ni túneles para automatizar el acceso. Los cambios de datos sí se comparten entre desarrollo y servidor porque ambos usan la misma base Supabase: esto es independiente de publicar código. No ejecutar pruebas automáticas sobre esa base.


Para administrar mediante la terminal de Guacamole:

```sh
systemctl status fundacion nginx clamav-daemon
systemctl restart fundacion
nginx -t && systemctl reload nginx
/srv/fundacion/.venv/bin/python /srv/fundacion/scripts/production-manage.py --env-file /etc/fundacion/backend.env preflight_production --services
```

Editar el entorno únicamente por un canal privado; después reiniciar `fundacion` y repetir salud/preflight. No incluir sus valores en capturas, incidencias ni Git. Para actualizar código, generar otro artefacto verificado y revisar las migraciones antes de aplicarlas; no reemplazar documentos ni el entorno al extraer una nueva versión.


### Certificado CA de Supabase instalado

El 04-12-2026 se instaló el certificado descargado por el titular desde Supabase en /usr/local/share/fundacion/supabase-ca.crt, propiedad de root y permisos 644; directorio 755. Es una CA pública, no una clave privada, y no se añadió al almacén global del sistema. Sujeto Supabase Root 2021 CA; vence el 26-04-2031. Huella SHA-256: 807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa.

Antes de activar la configuración se comprobó SELECT 1 mediante una conexión independiente con sslmode=verify-full y esa CA. La validación verifica cadena y nombre del servidor, además del cifrado. Después se conservaron respaldos privados del entorno, se configuraron POSTGRES_SSLMODE=verify-full y POSTGRES_SSLROOTCERT=/usr/local/share/fundacion/supabase-ca.crt en /etc/fundacion/backend.env y se reinició fundacion. El archivo local .env.servidor conserva la ruta Linux del destino; no usarlo como entorno Windows. .env.shared no fue modificado.

Para renovar, descargar la CA del proyecto por un canal confiable, comprobar vigencia y probarla antes de sustituir el archivo. No desactivar la validación para resolver un fallo de certificados. Mantener supervisión de caducidad y revisar avisos de rotación de Supabase.


### Respaldo cifrado de PostgreSQL y Supabase Storage

Los scripts scripts/backup-cloud.py y scripts/verify-cloud-backup.py requieren los clientes PostgreSQL 17 en PATH y las dependencias Python del proyecto. Se ejecutan desde un computador autorizado, fuera del servidor del curso. La configuración privada se lee sin imprimir secretos; la CA local se indica por separado porque .env.servidor contiene una ruta Linux.

```powershell
.venv\Scripts\python.exe scripts/backup-cloud.py --env-file .env.servidor --ca-file backups/prod-ca-2021.crt --output-dir backups/external-ready --key-dir backups/recovery-keys
```

La copia usa TLS verify-full, pg_dump custom del esquema public y snapshot compartido con los conteos del manifiesto. Incluye objetos privados del bucket, validando hashes de documentos registrados. No incluye esquemas internos, roles administrados ni secretos de Supabase. Storage no ofrece snapshot transaccional conjunto con PostgreSQL; durante una copia de entrega conviene evitar cambios documentales y repetir si cambian los originales. La falta de un documento detiene la operación por defecto. --allow-missing-documents permite conservar una copia expresamente incompleta, con inventario de originales ausentes; nunca acredita recuperación documental completa.

El archivo .facbackup usa AES-256-GCM con clave aleatoria distinta para cada copia, guardada en otra carpeta privada. Se verifica descifrado e integridad antes de eliminar el directorio temporal. Las carpetas nuevas restringen acceso al usuario del equipo en Windows. Si falla la operación, revisar y conservar los archivos parciales únicamente en privado. El límite actual del empaquetado en memoria es 512 MiB; no usar este procedimiento para bases mayores sin adaptar el cifrado a procesamiento por bloques.

Subir al Drive privado únicamente .facbackup, sha256.txt y el informe de verificación. Nunca subir recovery.key al mismo Drive, nunca compartir la carpeta mediante enlace público y nunca subir respaldos a GitHub. Guardar una copia de la clave en un medio privado separado: perderla impide recuperar el respaldo. No se ha instalado una tarea automática ni se ha definido borrado/retención de copias.

```powershell
.venv\Scripts\python.exe scripts/verify-cloud-backup.py --backup RUTA_AL_ARCHIVO.facbackup --key-file RUTA_A_recovery.key --work-dir backups/restore-checks
```

La comprobación crea un clúster PostgreSQL nuevo, con contraseña aleatoria y escucha solamente en localhost. Restaura dentro de una transacción, compara conteos de todas las tablas y hashes de los documentos disponibles, detiene el proceso y elimina exclusivamente ese destino temporal. No recibe credenciales de la base activa. El informe distingue integridad verificada de completitud; si faltan originales no se declara una recuperación completa. Para recuperar producción hay que preparar un destino aparte, configurar roles/servicios y validar la aplicación antes de cambiar conexiones.


Comprobación real del 04-12-2026: copia cifrada y descifrado verificados, restauración completa de las 50 tablas del esquema public en un clúster temporal local y comparación de conteos satisfactoria. El origen no se modificó. Se detectaron cinco referencias documentales en la base y cero objetos en el bucket privado; por tanto esta copia tiene complete=false y no recupera esos originales. No se borraron referencias ni se crearon archivos ficticios para ocultar la falta. Es necesario localizar los originales o solicitar su nueva carga por sus titulares antes de acreditar respaldo documental completo. La subida a Drive y descarga de verificación ya se realizaron; ver evidencia posterior.


Copia externa en Drive comprobada el 04-12-2026: se subieron el archivo cifrado .facbackup, sha256.txt y el informe de restauración a la cuenta contactoapoyocomunitario@gmail.com. La carpeta tiene acceso general Restringido y solo su propietario en la lista de acceso. Se descargó el respaldo desde Drive y su SHA-256 coincidió con el original local (3d62f4bccf3008399714bc843f2852d9dd08f0d92a504f239ebb6e53db5fb31e). La clave recovery.key no se subió. No hay programación automática: esta es una copia manual del 04-12-2026, marcada como incompleta por cinco documentos ausentes. Guardar además la clave en un medio privado separado del computador; esa segunda copia de clave queda a cargo del responsable.


Política provisional activada el 04-12-2026 por instrucción del responsable del proyecto: los plazos de config/retention-policy.json se copiaron al entorno privado del servidor y .env.servidor, se reinició fundacion y se comprobó coincidencia exacta en /api/session/ y visualización en /privacidad. El control pro12.E002 ya no se presenta. No se modificaron usuarios, documentos ni historial y no se habilitó eliminación automática. La guía operativa está en CONFIGURACION.md. No hay convenios declarados por el responsable que impongan otros plazos; reevaluar si esa situación cambia.


Recuperación documental posterior del 04-12-2026: se localizaron tres originales de constancias ficticias de inducción, con los mismos SHA-256 y tamaños registrados, en el directorio privado local. Se copiaron a Supabase Storage mediante selección explícita por ID y se verificaron sus hashes de vuelta. No se modificaron estados, revisiones, permisos ni scan_status: una copia de recuperación no equivale a aprobación documental ni análisis antimalware. La identidad ficticia y falta de validez de esas constancias se conserva. Quedan dos originales no localizados: PNG de un certificado de primeros auxilios y PDF de antecedentes, ambos rechazados. Se revisaron respaldos y archivos locales, incluidos ZIP, descargas y adjuntos disponibles; no se sustituyeron por archivos diferentes ni se borraron referencias. Se requiere aportar los originales o tramitar una nueva carga por el titular para resolver su ausencia. El respaldo inicial en Drive conserva su inventario histórico de cinco ausencias; una copia nueva debe reflejar dos.

Se corrigió el tratamiento del error de Storage HTTP 400 con cuerpo statusCode=404, error=not_found y message=Object not found; únicamente ese caso explícito se trata como archivo ausente. Otros fallos continúan bloqueando la operación. El comando copy_documents_to_supabase admite --document-id repetible para recuperar un subconjunto identificado, sin ignorar referencias inexistentes. Catorce pruebas de copia y Storage satisfactorias en base aislada.


Nueva copia 20261204T232836Z-1f3b6aff: 50 tablas, tres documentos incluidos y dos originales ausentes. Se descifró y restauró en un clúster PostgreSQL temporal; coincidieron conteos y hashes de los originales disponibles. SHA-256 del archivo cifrado: d84714c1e83dc10b6c1aa62ef659507acbbd851c799898dbf19f72ebacbc0caa. Se subieron a la cuenta Drive de respaldos el archivo cifrado, manifiesto SHA-256 e informe, en una carpeta nueva identificada con dos originales pendientes; no se reemplazó el respaldo anterior ni se subió la clave. La nueva descarga desde Drive no se ha repetido para esta versión. La corrección de compatibilidad está en GitHub y se utilizó en el proceso local de recuperación; requiere un despliegue posterior para incorporarla al código del servidor publicado.


### Originales históricos declarados no disponibles

La incidencia se almacena aparte del dictamen histórico: original_unavailable_at, original_unavailable_by y original_unavailable_reason. Se conservan ID, versión, hash, tamaño, fecha, estado rechazado, revisión y observación. La API expone estado efectivo unavailable, dictamen histórico y motivo; no devuelve enlace de descarga. El acceso autorizado al archivo ausente responde 410, mientras un tercero sigue recibiendo 404. No satisface requisitos de matching, postulaciones ni confirmaciones aunque antes estuviera aprobado; se cubren el flujo normal y la instantánea PostgreSQL. Una nueva carga crea otra versión y no borra la anterior.

El comando mark_original_unavailable exige responsable activo con permiso de revisión o una referencia explícita --authorized-maintenance para operación técnica de sistema, IDs explícitos y --apply; comprueba que el original realmente no existe y registra un evento de auditoría por documento. Ante fallos de Storage no presume ausencia; la operación es transaccional e idempotente. No ofrece una API pública para alterar disponibilidad ni un mecanismo para borrar originales.

El manifiesto de respaldo distingue missing_documents (ausencias inesperadas) de declared_unavailable_originals (incidencias históricas registradas). complete=true significa que se respalda el estado actual íntegro con todas sus incidencias; all_historical_originals_available=false indica que siguen existiendo originales históricos perdidos. No se simula recuperar esos archivos. La restauración compara las incidencias declaradas con las filas restauradas y verifica hashes de todos los originales disponibles.


En mantenimiento autorizado se registra actor de sistema (sin atribuir permisos de revisión a la cuenta del solicitante) y original_unavailable_responsible con la referencia humana de autorización. El comando es exclusivo de la terminal privada, no existe una API para invocarlo desde el navegador. Las migraciones son aditivas: no alteran dictámenes, hashes ni versiones existentes.


Aplicación real del 04-12-2026: versión e07e673846be instalada tras CI satisfactorio, migraciones aditivas documents.0003/0004 aplicadas y exactamente dos incidencias registradas con actor de sistema y autorización explícita del responsable del proyecto. Se comprobó la huella de los campos históricos de los cinco registros antes y después: idéntica. Ambos conservan rejected como dictamen y unavailable como estado efectivo; dos eventos de auditoría, respuesta autorizada 410 y ausencia de enlace en el serializador comprobadas. La web, sesión y salud PostgreSQL respondieron 200 por HTTPS después del despliegue.

Copia 20261204T234616Z-54c6dafc: restauración comprobada de 50 tablas, tres originales disponibles y dos incidencias históricas. complete=true acredita integridad del estado actual; missing_documents=0, declared_unavailable_originals=2 y all_historical_originals_available=false reflejan la pérdida histórica sin ocultarla. SHA-256 cifrado b4f35b63ce2f403aab9520fecc3136d8104b80fbddcfce61b9b64a25c371526b. Archivo cifrado, sha256 e informe subidos al Drive privado de respaldos, descargados y comparados con el original local. Acceso general Restringido, solo propietario; clave separada, no subida. No se eliminaron las copias históricas anteriores. Las tareas de respaldo/conservación siguen siendo manuales.
