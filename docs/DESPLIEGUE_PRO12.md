# Manual de despliegue y operación

Fundación Apoyo Comunitario

Conectamos personas, multiplicamos la ayuda

Sistema de Gestión de Voluntariados, PRO-12. Versión documental 1.4, 6 de diciembre de 2026.

Guía del equipo técnico para instalar, actualizar, verificar y recuperar la plataforma.

Sitio: https://apoyo-comunitario.alumnos.itlopez.com

Este manual corresponde a Debian, Nginx y Gunicorn en el servidor del curso, con PostgreSQL y Storage en Supabase. No contiene credenciales. Documenta procedimientos; su edición no ejecuta cambios en el servidor.

## Elige el procedimiento correcto

**Para:** Responsable técnico

Antes de abrir una terminal, identifica qué necesitas hacer. Instalar y actualizar son procedimientos diferentes.

| Tu situación | Comienza aquí |
|---|---|
| El sitio ya funciona y quieres publicar cambios | Capítulos 4 y 13: artefacto validado y actualización |
| Preparas una máquina nueva | Capítulos 2 a 12: arquitectura e instalación inicial |
| Compruebas una publicación | Capítulo 14: aceptación y evidencia |
| Necesitas una copia o comprobar recuperación | Capítulos 15 y 16: respaldo cifrado y restauración aislada |
| El sitio falla o debes volver a una versión previa | Capítulos 17 y 18: diagnóstico y reversión |

### Cómo leer los comandos

- **Debian / Bash:** ejecútalos en la terminal del servidor, mediante Guacamole. La instalación requiere una sesión privilegiada.
- **Windows / PowerShell:** ejecútalos en el computador autorizado, desde la raíz del repositorio.
- **Archivo de configuración:** edita únicamente el archivo indicado; no pegues ese contenido como un comando.
- Sustituye **COMMIT12** y **RUTA** por los valores reales antes de ejecutar. No son nombres de una versión existente.
- Ejecuta un bloque por vez y continúa solo si terminó correctamente. Ante un fallo, conserva la salida y revisa la causa antes del siguiente paso.

> Antes de comenzar: Coordina mantenimiento y respaldo. Desarrollo y producción utilizan actualmente la misma base Supabase: un cambio de datos local también puede afectar el sitio publicado. Las pruebas deben usar bases aisladas.

## Comprende la arquitectura publicada

**Para:** Equipo técnico y evaluador

El navegador llega al proxy HTTPS del curso. Este reenvía a Nginx; Nginx sirve React y deriva API y autenticación a Django mediante Gunicorn. PostgreSQL y los documentos privados permanecen en Supabase.

| Componente | Función y ubicación |
|---|---|
| Entrada pública | HTTPS del curso hacia Nginx, puerto 80 en 10.71.0.10 |
| Servidor | Debian 12; Python 3.11.2 observado en la instalación |
| Aplicación | /srv/fundacion; usuario de servicio fundacion |
| Backend | Gunicorn en 127.0.0.1:8000, sin exposición directa |
| Frontend | React compilado en frontend/dist; estáticos Django en backend/staticfiles |
| Datos y archivos | PostgreSQL y bucket privado volunteer-documents en Supabase |
| Servicios auxiliares | ClamAV interno, Gmail SMTP y Geoapify desde Django |

El acceso técnico se realiza por **https://aula.alumnos.itlopez.com**, con la conexión SSH autorizada del proyecto. No hay SSH público. El proxy observado fue **10.10.60.4**: confirma ese dato con el curso antes de instalar en otro entorno.

> Dos certificados diferentes: HTTPS público lo administra la institución. La CA de Supabase valida la conexión PostgreSQL. No se intercambian ni resuelven el mismo problema.

La autenticación de usuarios la gestiona Django. Supabase proporciona PostgreSQL y el almacenamiento privado de documentos.

## Prepara accesos y recursos

**Para:** Instalación y mantenimiento

Comprueba que cuentas con acceso autorizado al servidor y al repositorio privado, credenciales entregadas por un canal separado, espacio suficiente y una ventana acordada. No incluyas secretos en capturas o informes.

### Solo en una máquina nueva

Instala los componentes del sistema. Node se utiliza en CI o en el equipo de compilación; no hace falta en el servidor que recibe React ya compilado.

```bash
apt-get update
apt-get install -y python3 python3-venv python3-pip \
  nginx clamav-daemon clamav-freshclam \
  ca-certificates unzip
python3 --version
free -h
df -h
```

### Qué comprobar

La instalación actual funcionó con Python 3.11.2; CI utiliza Python 3.13. En otra versión, comprueba dependencias y pruebas antes de publicar. Reserva memoria y disco para la aplicación, firmas de ClamAV, versiones anteriores y preparación de nuevas entregas.

Para respaldar desde Windows se necesita el entorno Python del proyecto y los clientes PostgreSQL 17 en PATH, incluidos pg_dump, pg_restore, initdb y pg_ctl para la comprobación aislada.

> Punto de control: No continúes si faltan accesos, capacidad o una copia recuperable. No abras puertos públicos ni instales túneles para evitar las restricciones del curso.

## Obtén una versión aprobada

**Para:** Instalación y actualización

1. Abre **Actions** en el repositorio privado Acastillo1637/fundacion-apoyo-comunitario.
2. Elige el commit de main que quieres publicar. Comprueba backend, frontend y deployment, y después **Paquete de entrega validado**.
3. Descarga el artefacto **entrega-servidor-curso**. Se conserva un día; si expiró, genera otra ejecución validada y registra el commit.
4. Dentro encontrarás **fundacion-COMMIT12.zip** y su **.zip.sha256**. Ese ZIP interior es la entrega; no lo confundas con el contenedor descargado de Actions.
5. Transfiere ambos archivos por el canal de archivos autorizado de Guacamole. Si no está disponible, solicita un canal al administrador del curso. Guarda la entrega en un directorio privado, por ejemplo /root/entrega.

### Qué contiene y qué no

Incluye código, React compilado, estáticos, locks, plantillas y RELEASE_MANIFEST.json. No contiene la base, documentos privados, dependencias instaladas ni secretos. El ZIP de código no es un respaldo de datos.

Como alternativa, desde un checkout limpio y con dependencias instaladas puedes generar el paquete localmente:

```powershell
.venv\Scripts\python.exe scripts/build-release.py
```

> Recuerda: Subir un commit a GitHub no actualiza el servidor. La publicación sigue siendo manual y requiere verificar el artefacto elegido.

## Verifica y prepara el paquete

**Para:** Instalación y actualización

Sustituye COMMIT12 por los doce caracteres iniciales del commit seleccionado. Utiliza un directorio de preparación nuevo, fuera de la instalación activa.

```bash
cd /root/entrega
sha256sum -c fundacion-COMMIT12.zip.sha256
unzip -l fundacion-COMMIT12.zip
```

El checksum debe indicar **OK**. Antes de extraer, inspecciona las entradas: rechaza rutas absolutas, segmentos de subida de directorio, enlaces simbólicos y archivos de secretos. Confirma el contenido esperado, no solo el nombre del ZIP.

```bash
STAGE=/srv/fundacion-release-COMMIT12
test ! -e "$STAGE" && mkdir -m 755 "$STAGE"
unzip fundacion-COMMIT12.zip -d "$STAGE"
```

Comprueba el commit y cada ruta, tamaño y SHA-256 de **RELEASE_MANIFEST.json** contra el paquete recibido. El anexo del capítulo 20 permite hacerlo con Python estándar, sin ejecutar la aplicación. El manifiesto identifica archivos, pero no sustituye confiar en el origen privado del artefacto. Detente ante cualquier diferencia o archivo inesperado.

### Permisos del código nuevo

Después de verificar, asegura lectura del código por el servicio. Estos comandos se aplican solo al directorio nuevo, antes de crear el entorno virtual; nunca sobre documentos o secretos.

```bash
chown -R root:root "$STAGE"
find "$STAGE" -type d -exec chmod 755 {} +
find "$STAGE" -type f -exec chmod 644 {} +
```

> Punto de control: Conserva el ZIP, su checksum, el commit y el registro de verificación. El código nuevo todavía no debe sustituir /srv/fundacion.

## Prepara usuario y entorno Python

**Para:** Instalación inicial

En una máquina nueva, crea la cuenta de servicio y las rutas privadas. Si ya existen, comprueba su configuración en vez de repetir el alta.

```bash
adduser --system --group --no-create-home fundacion
install -d -o root -g root -m 700 /etc/fundacion
install -d -o fundacion -g fundacion -m 700 \
  /var/lib/fundacion/documents
install -d -o root -g root -m 755 /opt/fundacion/venvs
```

### Un entorno que no cambie de ruta

Los ejecutables de un entorno virtual guardan rutas absolutas. Para esta instalación y futuras actualizaciones, crea cada entorno en una ruta estable y enlázalo desde la versión preparada. Conserva STAGE del capítulo anterior.

```bash
VENV=/opt/fundacion/venvs/COMMIT12
test ! -e "$VENV" && python3 -m venv "$VENV"
"$VENV/bin/pip" install \
  -r "$STAGE/backend/requirements.production.lock"
"$VENV/bin/pip" check
ln -s "$VENV" "$STAGE/.venv"
```

> Resultado esperado: pip check termina sin incompatibilidades y .venv apunta al entorno correcto. No muevas el entorno virtual al renombrar el directorio de código.

El servidor actual puede enlazar a un entorno dentro de una versión anterior. Comprueba **readlink -f /srv/fundacion/.venv** antes de limpiar directorios: no borres su destino mientras esté en uso.

## Configura secretos y conexión a Supabase

**Para:** Instalación inicial

Copia la plantilla pública **.env.example** al destino privado y completa los valores por el canal autorizado. El archivo no se carga automáticamente desde el repositorio.

```bash
install -o root -g root -m 600 "$STAGE/.env.example" \
  /etc/fundacion/backend.env
```

| Grupo | Qué completar |
|---|---|
| Aplicación | DJANGO_DEBUG=false; DEPLOYMENT_TARGET=server; PUBLIC_APP_URL con HTTPS real |
| Dominio | DJANGO_ALLOWED_HOSTS sin esquema; DJANGO_CSRF_TRUSTED_ORIGINS con origen HTTPS exacto |
| Clave Django | DJANGO_SECRET_KEY privada; conserva la existente si mantienes la base |
| PostgreSQL | DATABASE_ENGINE=postgresql y host, puerto, base, usuario y contraseña de Connect en Supabase |
| TLS PostgreSQL | POSTGRES_SSLMODE=verify-full y POSTGRES_SSLROOTCERT con la ruta de la CA |
| Storage | DOCUMENT_STORAGE_BACKEND=supabase; URL del proyecto, clave privada service_role y bucket |
| Documento temporal | PRIVATE_DOCUMENT_ROOT=/var/lib/fundacion/documents |

Mantén el directorio privado con modo 700 y el archivo con modo 600, propiedad root:root. systemd lee el entorno antes de ejecutar Gunicorn como fundacion. No imprimas el archivo para incluirlo en evidencia.

> En una actualización: Conserva el archivo existente. Copiar otra vez la plantilla borraría su configuración. La clave Django también interviene en firmas, sesiones y cifrado de segundo factor; no la regeneres sin un procedimiento específico.

## Instala la CA y protege los documentos

**Para:** Instalación y revisión de configuración

### Certificado de PostgreSQL

Obtén la CA desde el proyecto Supabase por un canal confiable. Instálala como **/usr/local/share/fundacion/supabase-ca.crt**, con archivo 644 y directorio 755. Mantén **POSTGRES_SSLMODE=verify-full** para comprobar certificado y nombre del servidor.

La CA documentada vence el **26 de abril de 2031**. Su SHA-256 es:

```text
807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa
```

Compara la huella de tu archivo; ante una renovación, verifica su procedencia y registra el cambio. No rebajes la validación TLS para resolver un error de conexión.

### Bucket privado

1. En Supabase Storage, prepara **volunteer-documents** como bucket privado.
2. Restringe a PDF, PNG y JPEG, con límite de 10 MB por archivo.
3. Revisa las políticas globales y del bucket: ningún cliente anónimo debe poder obtener documentos.
4. Guarda la clave service_role solo en Django. La aplicación valida usuario y documento antes de acceder al almacenamiento.

> Punto de control: React no recibe contraseñas de PostgreSQL ni claves privadas de Storage. No uses prefijos VITE_ para secretos y no publiques el bucket para facilitar descargas.

## Prepara correo, mapas y conservación

**Para:** Instalación y mantenimiento

### Recuperación de contraseña por Gmail

Configura el backend SMTP, el remitente y la contraseña de aplicación en el archivo privado. No uses la contraseña normal de Google ni la publiques.

| Variable | Configuración SMTP vigente |
|---|---|
| EMAIL_BACKEND | django.core.mail.backends.smtp.EmailBackend |
| EMAIL_HOST y EMAIL_PORT | smtp.gmail.com y 587 |
| EMAIL_USE_TLS y EMAIL_USE_SSL | true y false, respectivamente |
| EMAIL_HOST_USER | contactoapoyocomunitario@gmail.com |
| EMAIL_HOST_PASSWORD | Contraseña de aplicación, entregada de forma privada |
| DEFAULT_FROM_EMAIL | Remitente autorizado para esa cuenta |

OAuth no es el método activo. No completes variables OAuth para intentar corregir una conexión SMTP sin revisar antes el método configurado.

### Ubicaciones

Guarda **GEOAPIFY_API_KEY** en Django. El voluntario autoriza enviar su dirección al proveedor para calcular una referencia aproximada. Nominatim se reserva para lugares públicos; no lo utilices para domicilios particulares.

### Conservación

Copia el texto **notice** de config/retention-policy.json en **DATA_RETENTION_NOTICE**, en una sola línea. La política aprobada es provisional y su aplicación es manual; escribir el aviso no programa borrados ni respaldos.

> Verifica con una cuenta autorizada: La conexión SMTP por sí sola no acredita que el correo llegó. La prueba funcional debe comprobar recepción y cambio de contraseña, sin incluir el enlace en capturas.

## Habilita el análisis documental

**Para:** Instalación inicial

ClamAV debe funcionar solo dentro del servidor. Las cargas permanecen bloqueadas si no puede analizar; no suprimas ese control para completar una publicación.

1. Revisa la configuración de clamd para usar **TCPSocket 3310** y **TCPAddr 127.0.0.1**.
2. Mantén freshclam activo y comprueba que las firmas estén descargadas antes de validar una carga.
3. Si Debian activa clamd por socket, añade la escucha loopback en el drop-in indicado, sin borrar el socket Unix existente.

Archivo **/etc/systemd/system/clamav-daemon.socket.d/local-tcp.conf**:

```ini
[Socket]
ListenStream=127.0.0.1:3310
```

Debian / Bash, una vez revisada la configuración efectiva:

```bash
systemctl daemon-reload
systemctl enable --now clamav-freshclam
systemctl restart clamav-daemon.socket clamav-daemon
systemctl enable clamav-daemon.socket clamav-daemon
systemctl is-active clamav-daemon clamav-freshclam
ss -ltn | grep ':3310'
```

> Resultado esperado: Servicios activos y escucha TCP solo en 127.0.0.1:3310. No uses 0.0.0.0 ni abras ese puerto al exterior. Si faltan firmas o memoria, revisa el servicio antes de continuar.

El análisis del archivo no certifica su contenido, autenticidad o idoneidad del titular. La revisión documental autorizada sigue siendo necesaria.

## Configura Nginx y el servicio Django

**Para:** Instalación inicial

Usa las plantillas del paquete verificado. La plantilla **nginx-course.conf.example** corresponde al curso: el HTTPS termina en su proxy, no en esta máquina.

```bash
install -m 644 "$STAGE/deploy/fundacion.service.example" \
  /etc/systemd/system/fundacion.service
install -m 644 "$STAGE/deploy/nginx-course.conf.example" \
  /etc/nginx/sites-available/fundacion
ln -s /etc/nginx/sites-available/fundacion \
  /etc/nginx/sites-enabled/fundacion
```

Antes de habilitar, revisa un posible default_server previo y resuelve el conflicto sin desactivar sitios ajenos. Si el enlace ya existe, comprueba su destino en vez de crearlo de nuevo.

### Comprueba estos límites

- Gunicorn escucha en **127.0.0.1:8000**, como usuario fundacion; no utiliza runserver público.
- Nginx sirve **/srv/fundacion/frontend/dist** y estáticos Django. No hay una ruta pública a documentos privados ni al entorno.
- El acceso HTTP se limita al proxy confiable y loopback. Nginx sobrescribe Host y las cabeceras de origen según esa confianza.
- Mantén las restricciones del servicio y su directorio privado escribible.

La plantilla comprime JavaScript y CSS solo en **/assets/**. Conserva **gzip_proxied any** y **gzip_http_version 1.0** para el proxy del curso; no extiendas esa configuración a respuestas privadas. El capítulo 21 explica cómo verificarla.

```bash
nginx -t
systemctl daemon-reload
```

> Punto de control: nginx -t debe aprobar. DJANGO_TRUST_PROXY=true solo corresponde con esta cadena de confianza y Gunicorn inaccesible desde internet. No uses la plantilla de TLS propio ni certificados ficticios para este entorno.

## Aplica el esquema e inicia la instalación

**Para:** Solo una instalación nueva

Define una función de terminal para ejecutar comandos Django con el código preparado y el archivo privado. No ejecuta ninguna acción por sí sola.

```bash
manage_release() {
  "$STAGE/.venv/bin/python" \
    "$STAGE/scripts/production-manage.py" \
    --env-file /etc/fundacion/backend.env "$@"
}
manage_release check --deploy
manage_release migrate --plan
```

Revisa el plan y la copia antes de aplicar **manage_release migrate --noinput**. Si conectas la base existente, no importes dumps ni ejecutes semillas. Solo en una base nueva y autorizada, ejecuta **manage_release setup_roles** y **manage_release createsuperuser**; escribe la contraseña en el diálogo privado, nunca como argumento.

Una vez revisada la instalación, comprueba que /srv/fundacion no existe antes de activar:

```bash
test ! -e /srv/fundacion && mv "$STAGE" /srv/fundacion
systemctl enable --now fundacion nginx
nginx -t && systemctl reload nginx
```

El paquete ya contiene React y estáticos. Si falta la compilación, genera otra entrega. **collectstatic --noinput** con el wrapper regenera estáticos Django, pero no compila React.

> Resultado esperado: Servicio activo y código en /srv/fundacion, con .venv enlazado a la ruta estable. Continúa con la verificación del capítulo 14 antes de aceptar la publicación.

## Actualiza el servidor publicado

**Para:** Publicar una versión nueva

1. Registra la versión activa desde **/srv/fundacion/RELEASE_MANIFEST.json**. Coordina mantenimiento y una copia verificada.
2. Obtén, verifica y prepara el artefacto como en los capítulos 4 y 5. No sobrescribas el directorio activo.
3. Crea para la nueva versión un entorno estable en **/opt/fundacion/venvs/COMMIT12**, instala su lock y comprueba pip check como en el capítulo 6. Conserva el entorno actual.
4. Define manage_release con STAGE nuevo, como en el capítulo 12, y revisa **check --deploy** y **migrate --plan**. Mantén /etc/fundacion/backend.env y su clave Django.
5. Detén fundacion durante la ventana acordada. Aplica únicamente las migraciones revisadas con **manage_release migrate --noinput**. Si fallan, no actives el código nuevo.

Debian / Bash, después de completar esos controles. PREVIOUS debe ser un directorio nuevo que identifique el cambio:

```bash
PREVIOUS=/srv/fundacion-before-COMMIT12
systemctl stop fundacion
test ! -e "$PREVIOUS" && \
  mv /srv/fundacion "$PREVIOUS"
mv "$STAGE" /srv/fundacion
systemctl start fundacion
```

Ejecuta cada paso solo si el anterior terminó bien. Recarga Nginx únicamente si cambió su configuración y nginx -t aprobó. Realiza la aceptación del capítulo 14 y registra commit, operador, fecha y ruta anterior.

> Detente si hay riesgo de datos: Una migración destructiva o incompatible requiere revisión y autorización específicas. No borres versiones que contienen el destino real del entorno virtual activo.

## Comprueba antes de aceptar

**Para:** Toda publicación

Ejecuta desde la terminal privilegiada del servidor:

```bash
/srv/fundacion/.venv/bin/python \
  /srv/fundacion/scripts/production-manage.py \
  --env-file /etc/fundacion/backend.env \
  preflight_production --services
systemctl is-active fundacion nginx clamav-daemon
curl -fsS https://apoyo-comunitario.alumnos.itlopez.com/api/health/live/
curl -fsS https://apoyo-comunitario.alumnos.itlopez.com/api/health/ready/
```

Preflight revisa configuración, CA, base, migraciones, Storage, SMTP y antivirus. No modifica datos ni envía correo. No sustituye la prueba real de recepción o los recorridos de navegador. W005/W021 son avisos de alcance HSTS: no cambies políticas del dominio institucional para silenciarlos.

| Comprueba en la web | Resultado esperado |
|---|---|
| Portada, acceso y recarga de rutas | Cargan sin errores ni exposición de archivos .env |
| Acceso por perfil y recuperación | Permisos correctos; correo recibido y cambio autorizado |
| Documentos | Análisis requerido; descarga propia, sin acceso ajeno |
| Matching y mapa | Requisitos y motivos claros; ubicación autorizada; sin candidatos en convocatorias cerradas |
| Avisos y listados | Avisos centrados; Página X de Y y controles Primera / Última |
| WhatsApp y cupos | Apertura separada de envío; confirmación de cupo independiente |

La versión publicada **f8bbec51f61f** tiene CI **47703331048** aprobado: 440 pruebas backend y 98 frontend. La [publicación de rendimiento](PUBLICACION_RENDIMIENTO_2026-12-06.md) reúne 498 archivos verificados, salud HTTPS 200, compresión externa y controles de acceso. No requirió nuevas migraciones. El [ensayo integral anterior](ENSAYO_INTEGRAL_FINAL.md) conserva su circuito de escritura aislado y fecha. Subir commits no actualiza automáticamente el servidor.

## Genera un respaldo cifrado externo

**Para:** Responsable autorizado de respaldos

Desde Windows, en la raíz del proyecto, con clientes PostgreSQL 17 en PATH:

```powershell
.venv\Scripts\python.exe scripts/backup-cloud.py `
  --env-file .env.servidor `
  --ca-file backups/prod-ca-2021.crt `
  --output-dir backups/external-ready `
  --key-dir backups/recovery-keys
```

La CA local sustituye la ruta Linux del entorno del servidor. La copia incluye dump custom del esquema public, conteos y objetos privados con hashes. Excluye secretos y esquemas internos administrados por Supabase. El empaquetado actual está limitado a 512 MiB en memoria.

### Conserva dos piezas separadas

- **.facbackup:** respaldo cifrado. Súbelo al Drive privado autorizado con su sha256.txt e informe de verificación.
- **recovery.key:** clave necesaria para abrirlo. Custódiala fuera de ese Drive y separada del respaldo, con un responsable identificado.

Mantén el acceso de Drive como **Restringido**. Descarga la copia subida y compara su SHA-256 con el original, mediante **Get-FileHash -Algorithm SHA256 RUTA.facbackup**. No des por válida la copia solo porque aparece en Drive.

> Punto de control: Evita cambios documentales durante la copia: base y Storage no tienen snapshot conjunto. Ante una ausencia inesperada, investiga y repite; no uses --allow-missing-documents para presentar una copia incompleta como completa.

Las incidencias históricas declaradas permanecen identificadas. No se borran registros ni se inventan originales para obtener un resultado favorable.

## Comprueba la restauración y prepara una recuperación

**Para:** Responsable técnico de recuperación

Sustituye RUTA por el respaldo y la clave correspondientes a la misma copia. Ejecuta en el computador autorizado:

```powershell
.venv\Scripts\python.exe scripts/verify-cloud-backup.py `
  --backup RUTA.facbackup `
  --key-file RUTA/recovery.key `
  --work-dir backups/restore-checks
```

La herramienta descifra, verifica hashes y restaura en un clúster PostgreSQL temporal en localhost. Comprueba tablas y archivos y elimina solo ese destino temporal. **No restaura la base activa de Supabase.**

### Evidencia disponible

La copia histórica del 05-12-2026 **20261205T025910Z-05ffdc0d**, anterior a f48ec7a, restauró 51 tablas y 3 archivos: ninguna ausencia inesperada y 2 originales históricos declarados no disponibles. La copia cifrada se descargó de Drive y su SHA-256 coincidió. La clave de recuperación se conserva separada y no se subió a Drive. Véase la evidencia del ensayo integral final.

### Si necesitas recuperar el servicio

Prepara otra base vacía y un bucket privado nuevo. En un espacio privado, descifra y verifica el manifiesto; restaura public sin propietarios ni ACL ajenos, en una transacción, y repón objetos con sus claves y hashes. Conserva las incidencias declaradas.

Configura aparte secretos, permisos del proveedor y servicios. Valida esquema, conteos, permisos y descargas en el destino nuevo antes de cambiar conexiones. Conserva el origen hasta aceptar la recuperación. Este proceso requiere supervisión técnica; la comprobación automática local no ejecuta ese cambio de producción.

> Recuerda: complete=true describe la integridad del estado respaldado. No significa que existan todos los originales históricos; all_historical_originals_available=false conserva esa limitación.

## Diagnostica sin reducir protecciones

**Para:** Operación e incidentes

```bash
systemctl status fundacion nginx clamav-daemon clamav-freshclam
journalctl -u fundacion --since '30 minutes ago' --no-pager
nginx -t
free -h
df -h
readlink -f /srv/fundacion/.venv
```

| Síntoma | Revisa primero |
|---|---|
| 502 o servicio caído | fundacion, ruta del intérprete, dependencias y journal |
| Salud ready con 503 | Host, puerto, usuario, CA y disponibilidad de Supabase |
| Error CSRF al entrar | Dominio, cookies, origen HTTPS y cabeceras del proxy confiable |
| No llega recuperación | SMTP, STARTTLS, contraseña de aplicación, remitente y spam |
| Cargas bloqueadas | Socket de ClamAV, firmas, estado y memoria |
| Mapa sin referencias | Coordenadas, consentimiento, filtro, página y Geoapify |

> No omitas los controles: Conserva CSRF, HTTPS, verify-full y análisis documental. No arranques runserver público ni marques archivos como limpios para evitar el error.

Comparte solo extractos necesarios de logs, sin secretos ni datos personales. El formato de acceso omite URI para evitar registrar tokens de recuperación; la auditoría funcional permanece en la base.

## Revierte con criterio y deja trazabilidad

**Para:** Recuperación de una actualización fallida

### Si solo necesitas volver al código anterior

1. Comprueba que el esquema y los datos siguen siendo compatibles con la versión anterior.
2. Detén fundacion y conserva el directorio fallido para investigar.
3. Devuelve la versión anterior a /srv/fundacion y comprueba su .venv y permisos.
4. Inicia el servicio y repite salud y aceptación. Registra motivo, versión y resultado.

Si hubo cambios incompatibles de datos, no improvises migraciones inversas: prepara recuperación en otro destino con el responsable y la copia verificada. Volver al código no revierte automáticamente una migración.

### Operación que debe quedar acordada

- Responsables y suplentes de publicación, copias, restauración y privacidad.
- Calendario de respaldos y comprobaciones, renovación de credenciales y certificados.
- Custodia externa de recovery.key y entrega privada de accesos.
- Cuánta información puede perderse y cuánto tiempo se acepta para recuperar: RPO y RTO aún no están aprobados.

La política config/retention-policy.json está publicada, pero su ejecución, los respaldos y la subida a Drive son manuales. Los respaldos tienen conservación provisional de 90 días, sujeta a retenciones justificadas; revisa antes de borrar.

> Para el cierre: Confirma continuidad del servidor académico. Declara los dos originales históricos no disponibles y las tareas manuales. Las pruebas documentadas no equivalen a pentest externo ni certificación normativa.

## Consulta los recursos de entrega

**Para:** Equipo técnico y evaluador

Usa estos documentos y archivos del mismo commit que vayas a instalar. Las credenciales siempre se entregan por separado.

- [Configuración y variables](CONFIGURACION.md).
- [Plantilla pública de producción](../.env.example).
- [Nginx del curso](../deploy/nginx-course.conf.example) y [servicio systemd](../deploy/fundacion.service.example).
- [Política de conservación](../config/retention-policy.json).
- [Pruebas y límites de seguridad](VALIDACION_SEGURIDAD_PRO12.md).
- [Ensayo integral final](ENSAYO_INTEGRAL_FINAL.md).
- [CI de la versión publicada f8bbec5](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47703331048).
- [Manual de usuarios](MANUAL_USUARIOS.md).

### Registro mínimo de cada publicación

Anota fecha y operador; commit y ejecución de CI; checksum del artefacto; ubicación de la versión anterior y del entorno virtual; respaldo utilizado; plan de migraciones; resultados de preflight, salud y recorridos; incidencias y decisión de aceptación o reversión.

No rellenes la evidencia con resultados esperados: registra lo observado. No incluyas entorno privado, contraseña de aplicación, claves de Supabase, recovery.key ni enlaces de recuperación.

El cierre de convocatorias vencidas se evalúa al consultar el listado autorizado, según la hora de término; no es una tarea cron ni registra asistencia.

> Versión documental: Edición 1.4, actualizada al 06-12-2026. Versión funcional publicada: f8bbec51f61f. La [recepción formal y decisiones pendientes](ACTA_ENTREGA_PRO12.md) se registra por separado; este manual no acredita firmas ni activa tareas automáticas.

## Anexo: verifica el manifiesto del ZIP

**Para:** Validación del paquete

En /root/entrega, después del checksum y antes de extraer, sustituye COMMIT12 en el nombre y ejecuta el bloque. Solo utiliza bibliotecas estándar de Python; lee el ZIP sin ejecutar su código ni escribir sus archivos.

```bash
python3 - fundacion-COMMIT12.zip <<'PY'
import hashlib, json, stat, sys, zipfile
from pathlib import PurePosixPath
with zipfile.ZipFile(sys.argv[1]) as z:
    names = z.namelist()
    assert len(names) == len(set(names)), 'Rutas duplicadas'
    for entry in z.infolist():
        p = PurePosixPath(entry.filename)
        assert not p.is_absolute() and '..' not in p.parts
        assert '\\' not in entry.filename
        assert not stat.S_ISLNK(entry.external_attr >> 16)
    m = json.loads(z.read('RELEASE_MANIFEST.json'))
    expected = {row['path'] for row in m['files']}
    assert set(names) == expected | {'RELEASE_MANIFEST.json'}
    assert len(expected) == len(m['files'])
    for row in m['files']:
        data = z.read(row['path'])
        assert len(data) == row['bytes'], row['path']
        assert hashlib.sha256(data).hexdigest() == row['sha256']
    print('Manifiesto correcto. Commit:', m['commit'])
    print('Archivos verificados:', len(expected))
PY
```

Compara el commit completo impreso con el de Actions que autorizaste. Si aparece un error, no extraigas ni publiques. Revisa también la lista de archivos para descartar secretos: este bloque verifica estructura e integridad, no analiza el contenido de todos los archivos.

> Resultado esperado: Manifiesto correcto, commit coincidente y número de archivos verificados. El ZIP debe proceder del artefacto privado cuyo checksum comprobaste; un hash no acredita por sí solo su procedencia.

## Comprueba la carga y la compresión

**Para:** Publicación y diagnóstico de rendimiento

1. Desde un navegador, abre el sitio y entra a **Herramientas de desarrollador → Red**. Recarga y selecciona el archivo JavaScript de **/assets/**.
2. Comprueba **Content-Encoding: gzip**, el estado 200 o la reutilización de una copia válida y la diferencia entre tamaño transferido y tamaño del recurso. Repite con el CSS.
3. Revisa acceso, dashboard, notificaciones y convocatorias con una cuenta autorizada. Comprueba también cerrar sesión y el bloqueo de rutas privadas.
4. Registra versión, hora, red y varias muestras. Separa primera carga de visitas posteriores y tiempos de API de tiempos de pantalla.

### Comprobación desde terminal

Sustituye **ARCHIVO.js** por el nombre real observado en Red. Este comando consulta solo un recurso público; no requiere credenciales.

```bash
curl -sSI -H 'Accept-Encoding: gzip' \
  'https://apoyo-comunitario.alumnos.itlopez.com/assets/ARCHIVO.js'
```

Si gzip funciona en loopback pero no desde internet, revisa el proxy y las dos directivas del capítulo 11. Valida con **nginx -t** antes de recargar. No desactives TLS, CSRF o permisos para acelerar la respuesta.

### Referencia comprobada del 06-12-2026

| Comprobación | Antes y después publicados |
|---|---|
| JavaScript y CSS iniciales | 589839 → 118947 bytes transferidos; cerca de 80 % menos |
| Sesión autenticada | 1281–1283 → 962–963 ms |
| Listado de convocatorias | 1754–1902 → 1275–1283 ms |

Estas muestras corresponden al mismo equipo de medición. No garantizan carga instantánea: notificaciones se mantuvo alrededor de 0,81 s y la primera lectura depende de Supabase. Consulta método, versiones y límites en [Rendimiento](RENDIMIENTO.md).
