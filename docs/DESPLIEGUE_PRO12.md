# Manual de despliegue y operación

Fundación Apoyo Comunitario, PRO-12. Versión documental 1.0, 4 de diciembre de 2026. Dirigido al equipo técnico y al evaluador. No contiene contraseñas ni autoriza cambios de datos por sí mismo.

## 1. Arquitectura y alcance

El sitio vigente es https://apoyo-comunitario.alumnos.itlopez.com. React compilado se sirve desde Nginx; Django y Gunicorn procesan la API y la autenticación. PostgreSQL y los archivos privados están en Supabase. No se utiliza Supabase Auth ni Vercel en este despliegue.

| Componente | Ubicación y función |
|---|---|
| Acceso administrativo | https://aula.alumnos.itlopez.com, conexión SSH del proyecto mediante Guacamole |
| Servidor | Debian 12, dirección privada 10.71.0.10; Python 3.11.2 comprobado en la instalación |
| Entrada pública | Proxy HTTPS del curso hacia Nginx en puerto 80; proxy observado 10.10.60.4 |
| Aplicación | /srv/fundacion; Gunicorn en 127.0.0.1:8000, usuario sin login fundacion |
| Frontend y estáticos | /srv/fundacion/frontend/dist y /srv/fundacion/backend/staticfiles |
| Secretos | /etc/fundacion/backend.env, root:root, modo 600; directorio modo 700 |
| Documentos | Bucket privado volunteer-documents, acceso únicamente mediante Django autorizado |
| Antivirus | ClamAV interno, 127.0.0.1:3310; las cargas se bloquean si no puede analizar |
| Correo y ubicación | Gmail SMTP con contraseña de aplicación; Geoapify desde el backend |

No existe SSH público. No abrir puertos, instalar túneles ni cambiar el proxy institucional para seguir este manual. El certificado HTTPS público lo administra la institución; la CA de Supabase es un certificado diferente, utilizado para validar PostgreSQL.

El procedimiento distingue instalación inicial, actualización y recuperación. Sobre el servidor ya publicado se utiliza la sección 5: no reinstalar ni recrear usuarios. Desarrollo y producción comparten actualmente Supabase: modificar datos en desarrollo también afecta el sitio publicado. Las pruebas automáticas deben usar exclusivamente bases aisladas.

## 2. Preparación y responsabilidades

El responsable técnico necesita acceso autorizado a Guacamole y al repositorio privado, una ventana de mantenimiento y una copia verificada antes de aplicar migraciones. Las credenciales se entregan por canal privado separado; no se incluyen en el informe ni en capturas.

Para una instalación nueva, preparar Debian con Python y venv, Nginx, ClamAV y certificados CA:

```bash
apt-get update
apt-get install -y python3 python3-venv python3-pip nginx clamav-daemon clamav-freshclam ca-certificates unzip
python3 --version
```

La versión 3.11.2 y el lock de producción funcionaron en el servidor actual; CI utiliza Python 3.13. En otro servidor comprobar instalación del lock, pip check y pruebas antes de publicar. Node se necesita en el equipo de compilación o CI, no en el servidor que recibe el frontend compilado. Reservar recursos suficientes para aplicación y firmas de ClamAV; comprobar memoria y disco con free -h y df -h.

Para respaldos se utiliza un computador autorizado con las dependencias Python del proyecto y clientes PostgreSQL 17 en PATH. La clave de cifrado se custodia separada de Drive y del respaldo.

## 3. Obtener y verificar la entrega

En GitHub, abrir Actions del repositorio Acastillo1637/fundacion-apoyo-comunitario. Seleccionar el commit de main que se desea instalar. Backend, frontend y deployment deben terminar correctamente; después aparece el trabajo Paquete de entrega validado.

Descargar el artefacto privado entrega-servidor-curso. Caduca al día: si expiró, generar otra ejecución validada. Registrar commit y ejecución. El artefacto exterior contiene un ZIP fundacion-COMMIT.zip y su archivo .sha256; no confundir ambos ZIP.

Transferirlos mediante el panel de archivos autorizado de la conexión Guacamole y comprobar dónde quedaron. Si la conexión no ofrece transferencia, solicitar al administrador del curso un canal autorizado. No publicar el repositorio ni copiar un token permanente de GitHub al servidor. Colocar el ZIP interior y su .sha256 en un directorio privado, por ejemplo /root/entrega.

El paquete contiene código, frontend compilado, estáticos, locks, plantillas y manifiesto. No contiene la base, documentos, claves, entornos reales ni la recuperación de respaldos. Un ZIP de código no es un respaldo de datos.

Verificar en el servidor, sustituyendo el nombre por el del artefacto recibido:

```bash
cd /root/entrega
sha256sum -c fundacion-COMMIT.zip.sha256
unzip -l fundacion-COMMIT.zip
```

El hash debe coincidir. Extraer en un directorio nuevo de preparación, nunca directamente sobre la instalación activa. Rechazar rutas absolutas, segmentos .., enlaces simbólicos y cualquier secreto dentro del paquete. Comprobar cada ruta y SHA-256 contra RELEASE_MANIFEST.json, y que su commit corresponde al CI seleccionado, antes de ejecutar código. Si falla una comprobación, detener la instalación y volver a obtener el artefacto.

Para generar el mismo paquete desde un checkout limpio, con dependencias instaladas:

```powershell
.venv\Scripts\python.exe scripts/build-release.py
```

La herramienta rechaza un checkout con cambios sin guardar. Preferir el artefacto de CI para evitar compilar con cambios locales ajenos a la versión entregada.

## 4. Instalación inicial

Esta sección se aplica solo a una máquina nueva. Una vez verificado y extraído el paquete en /srv/fundacion, crear el usuario y las rutas privadas:

```bash
adduser --system --group --no-create-home fundacion
install -d -o root -g root -m 700 /etc/fundacion
install -d -o fundacion -g fundacion -m 700 /var/lib/fundacion/documents
python3 -m venv /srv/fundacion/.venv
/srv/fundacion/.venv/bin/pip install -r /srv/fundacion/backend/requirements.production.lock
/srv/fundacion/.venv/bin/pip check
```

El código y el entorno virtual deben ser legibles y ejecutables por fundacion, sin permitir escritura al servicio. No cambiar permisos recursivamente sobre documentos o secretos para resolver errores de acceso.

### 4.1 Configuración privada

Copiar la plantilla pública .env.example a /etc/fundacion/backend.env, completar por canal privado y mantener root:root, modo 600. systemd lo lee antes de ejecutar Gunicorn como fundacion. El wrapper administrativo se invoca desde la terminal privilegiada: no conceder lectura del entorno a otros usuarios.

| Grupo | Valores y origen |
|---|---|
| Aplicación | DJANGO_DEBUG=false, DEPLOYMENT_TARGET=server, PUBLIC_APP_URL con el HTTPS real |
| Hosts y CSRF | DJANGO_ALLOWED_HOSTS sin esquema; DJANGO_CSRF_TRUSTED_ORIGINS con el origen HTTPS exacto; no usar comodines |
| Clave Django | Conservar DJANGO_SECRET_KEY existente si se conserva la base; una rotación exige un procedimiento aparte |
| PostgreSQL | DATABASE_ENGINE=postgresql; host, puerto, usuario y contraseña desde Connect del proyecto Supabase |
| TLS PostgreSQL | POSTGRES_SSLMODE=verify-full; POSTGRES_SSLROOTCERT=/usr/local/share/fundacion/supabase-ca.crt |
| Storage | DOCUMENT_STORAGE_BACKEND=supabase; URL del proyecto, clave privada service_role y bucket volunteer-documents |
| SMTP | smtp.gmail.com, puerto 587, TLS true y SSL false; usuario contactoapoyocomunitario@gmail.com y contraseña de aplicación |
| Mapas | GEOAPIFY_API_KEY privada; no usar prefijo VITE_ para secretos |
| Control documental | CLAMAV_HOST=127.0.0.1, CLAMAV_PORT=3310 y PRIVATE_DOCUMENT_ROOT=/var/lib/fundacion/documents |
| Conservación | Copiar notice de config/retention-policy.json a DATA_RETENTION_NOTICE como una sola línea |

DJANGO_TRUST_PROXY=true solo es apropiado con Gunicorn inaccesible desde internet y Nginx sobrescribiendo la cabecera del proxy confiable. No desactivar CSRF, HTTPS o validación TLS ante errores.

Descargar la CA desde el proyecto Supabase por canal confiable e instalarla en la ruta indicada, archivo modo 644 y directorio 755. La CA instalada vence el 26-04-2031; SHA-256 807025ad50d4ed219d2c9c7d299c004f824eb00cf7f65afef607d07b72e6cafa. Comprobar futuras renovaciones antes de sustituirla; no incorporar certificados ajenos al almacén global.

El bucket debe ser privado, con PDF, PNG y JPEG y límite de 10 MB. Revisar también políticas generales de Storage: ningún cliente anónimo debe acceder. Django autoriza por usuario y objeto antes de usar la clave privada; esta nunca se entrega a React.

### 4.2 ClamAV, Nginx y systemd

Configurar clamd para escuchar exclusivamente en loopback y mantener freshclam activo. En Debian con activación por socket, el socket también debe escuchar en 127.0.0.1:3310. El despliegue actual añade esa escucha mediante /etc/systemd/system/clamav-daemon.socket.d/local-tcp.conf, sin eliminar el socket Unix. Validar la configuración efectiva antes de reiniciar. Nunca escuchar en 0.0.0.0 ni exponer 3310.

Instalar deploy/fundacion.service.example como /etc/systemd/system/fundacion.service. Mantener usuario fundacion, restricciones de systemd, directorio privado escribible y Gunicorn en loopback. Instalar deploy/nginx-course.conf.example como /etc/nginx/sites-available/fundacion y habilitarlo en sites-enabled. Resolver cualquier default_server previo sin desactivar sitios ajenos. Confirmar con la institución la IP del proxy antes de aplicar la lista de acceso.

En el curso, HTTPS termina antes de Nginx: no instalar certificados ficticios ni utilizar deploy/nginx.conf.example como si fuera la plantilla del curso. Esa otra plantilla corresponde a un servidor que termina TLS por sí mismo.

```bash
systemctl daemon-reload
nginx -t
systemctl enable --now clamav-freshclam clamav-daemon.socket clamav-daemon
```

### 4.3 Esquema e inicio

Desde /srv/fundacion, ejecutar con la configuración privada:

```bash
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env check --deploy
.venv/bin/python scripts/production-manage.py --env-file /etc/fundacion/backend.env migrate --plan
```

Respaldar y revisar el plan antes de ejecutar migrate --noinput con el mismo wrapper. Si se conecta la base existente, no importar dumps, crear usuarios ni ejecutar semillas. En una base nueva y autorizada, aplicar migraciones y ejecutar setup_roles explícitamente; crear el primer administrador mediante el procedimiento privado de Django, sin contraseña en la línea de comandos.

El ZIP ya contiene frontend y estáticos. Si faltan, generar otro paquete; collectstatic --noinput mediante el wrapper permite regenerar estáticos Django, no compila React.

```bash
systemctl enable --now fundacion nginx
systemctl reload nginx
/srv/fundacion/.venv/bin/python /srv/fundacion/scripts/production-manage.py --env-file /etc/fundacion/backend.env preflight_production --services
```

El preflight no envía correo ni modifica datos. Comprueba configuración, archivos, CA, PostgreSQL, migraciones, Storage, SMTP y respuesta del antivirus. Su éxito no prueba entrega de correo, todas las reglas de Storage o un flujo completo de navegador. W005/W021 son avisos por HSTS de subdominios y preload: no extender políticas al dominio institucional para silenciarlos.

## 5. Actualizar el servidor existente

Un push a GitHub no publica el sitio automáticamente. La actualización es manual y conserva /etc/fundacion/backend.env, la clave Django, PostgreSQL, Storage y los respaldos.

1. Seleccionar el commit con CI aprobado; descargar y verificar el artefacto según la sección 3. Registrar la versión instalada actual desde /srv/fundacion/RELEASE_MANIFEST.json.
2. Generar y comprobar respaldo externo; coordinar que no cambien documentos durante la copia y las migraciones.
3. Preparar /srv/fundacion-release-COMMIT sin sobrescribir el sitio. Comparar locks y crear un entorno virtual nuevo si cambian dependencias; ejecutar pip check. Revisar migrate --plan usando el código nuevo y la configuración privada.
4. Revisar impactos de esquema y compatibilidad hacia atrás. Ante una migración destructiva, detenerse y obtener autorización específica. La actualización rutinaria no borra ni restaura tablas.
5. Detener fundacion durante la ventana acordada. Aplicar únicamente las migraciones revisadas con el código nuevo, conservando el respaldo. Si fallan, no activar el código nuevo ni improvisar una reversión de datos.
6. Conservar el directorio anterior como /srv/fundacion-before-COMMIT. Mover la preparación a /srv/fundacion y comprobar su .venv, propietario y permisos. Reiniciar fundacion. Nginx mantiene las mismas rutas; recargarlo solo si se modificó su configuración y nginx -t pasó.
7. Ejecutar preflight y la lista de aceptación de la sección 6. Registrar commit, fecha, operador, resultado y ruta de la versión anterior. Conservarla hasta comprobar continuidad y respaldos.

En la instalación actual .venv puede ser un enlace a un directorio de una versión anterior. Comprobar readlink -f /srv/fundacion/.venv y no borrar ese destino al limpiar versiones. Una actualización no debe perder su intérprete ni cambiar secretos.

## 6. Verificación y evidencia de entrega

| Comprobación | Criterio de aceptación |
|---|---|
| Servicios y salud | systemctl is-active fundacion nginx clamav-daemon; HTTPS /api/health/live/ y /api/health/ready/ con 200 |
| Navegación | Portada, acceso y recarga directa de rutas; assets existentes; archivo .env nunca expuesto |
| Cuentas y correo | Acceso y cierre por rol; recuperación recibida y cambio real con cuenta autorizada |
| Documentos | Carga analizada y descarga propia; tercero o sesión ausente rechazados; no promover archivos sin análisis |
| Matching y mapa | Elegibilidad, motivos, ubicación aproximada y selección; sin revelar ubicaciones a usuarios sin permisos |
| Invitaciones | WhatsApp se puede reabrir; abrir no registra envío; Confirmar envío persiste sin asignar cupo |
| Participación | Aceptación, cupo y disponibilidad se verifican de nuevo; cancelación y reemplazo mantienen historial |
| Copias | Respaldo cifrado externo descargado con hash coincidente; restauración aislada satisfactoria |

Versión funcional publicada al cierre del 04-12-2026: 941f523d282f. CI 47452819184 aprobó 391 pruebas backend en PostgreSQL, 81 frontend, compilación, auditorías de dependencias, despliegue y paquete. Preflight del servidor sin errores, con W005/W021; salud y acceso HTTPS respondieron 200. Se comprobó la búsqueda ren con sugerencia Renca en la solicitud publicada, sin guardar datos de prueba.

El historial de revisiones anteriores y los límites de cobertura se consultan en VALIDACION_SEGURIDAD_PRO12.md. No se declara pentest externo, cumplimiento legal certificado ni ausencia total de vulnerabilidades. Las cuentas ficticias se conservan para demostración; no constituyen validación de títulos o certificados reales.

## 7. Respaldo externo y recuperación

En Windows, desde la raíz del proyecto, con clientes PostgreSQL 17 en PATH:

```powershell
.venv\Scripts\python.exe scripts/backup-cloud.py --env-file .env.servidor --ca-file backups/prod-ca-2021.crt --output-dir backups/external-ready --key-dir backups/recovery-keys
```

Se lee el entorno sin imprimirlo y se usa la CA local porque .env.servidor contiene una ruta Linux. La copia incluye dump custom de public, conteos y objetos privados con hashes; excluye secretos y esquemas internos administrados por Supabase. Storage y PostgreSQL no tienen snapshot conjunto: evitar cambios documentales y repetir si hubo modificaciones. El empaquetado actual tiene límite de 512 MiB en memoria.

La ausencia inesperada de un original detiene la copia. No utilizar --allow-missing-documents para presentar una entrega incompleta como completa. Las incidencias históricas declaradas se registran separadamente y no se ocultan.

Subir al Drive privado de contactoapoyocomunitario@gmail.com únicamente el .facbackup, sha256.txt y el informe de verificación. Conservar acceso Restringido. Guardar recovery.key en un medio privado distinto; nunca subirla al mismo Drive. Descargar el respaldo subido y comparar SHA-256 con Get-FileHash antes de dar la copia externa por comprobada.

```powershell
.venv\Scripts\python.exe scripts/verify-cloud-backup.py --backup RUTA.facbackup --key-file RUTA/recovery.key --work-dir backups/restore-checks
```

Las rutas RUTA se sustituyen por los archivos concretos recién creados. La herramienta descifra y restaura en un clúster local temporal, no en Supabase; comprueba tablas, hashes e incidencias y elimina solo ese destino temporal al finalizar. No es un comando de restauración de producción.

Última copia comprobada: 20261204T234616Z-54c6dafc, 50 tablas, 3 archivos disponibles, 0 ausencias inesperadas y 2 originales históricos declarados no disponibles. complete=true describe el estado actual íntegro; all_historical_originals_available=false informa que esos originales siguen perdidos. SHA-256 cifrado b4f35b63ce2f403aab9520fecc3136d8104b80fbddcfce61b9b64a25c371526b. La descarga de Drive coincidió. No se recrearon originales ni se borró historial.

Para recuperar producción, preparar otra base vacía y un bucket privado nuevo; no apuntar herramientas de restauración a la base activa. Descifrar en espacio privado, verificar el manifiesto y restaurar public sin propietarios ni ACL ajenos, dentro de una transacción. Reponer objetos con sus mismas claves y hashes, conservando incidencias. Configurar aparte secretos, roles de acceso del proveedor y servicios; los respaldos no los contienen. Validar migraciones, conteos, permisos y descargas en ese destino antes de cambiar conexiones. Mantener el origen hasta aceptar la recuperación. La recuperación completa en un proveedor alternativo requiere una operación técnica supervisada; el verificador automático solo acredita la restauración aislada local.

## 8. Operación, fallos y reversión

```bash
systemctl status fundacion nginx clamav-daemon clamav-freshclam
journalctl -u fundacion --since '30 minutes ago' --no-pager
nginx -t
free -h
df -h
```

No copiar logs completos a documentos públicos: pueden contener datos operativos. Los logs de acceso configurados omiten URI para no registrar tokens de recuperación. La auditoría funcional se conserva en la base.

| Síntoma | Diagnóstico y actuación |
|---|---|
| 502 o servicio caído | Revisar fundacion, ruta real de .venv, dependencias y journal; no arrancar runserver público |
| Salud ready 503 | Revisar conexión, puerto, usuario, CA y nombre del host Supabase; no reducir verify-full |
| Error CSRF al ingresar | Revisar dominio exacto, cookies, origen y cabecera del proxy confiable; no desactivar CSRF |
| Recuperación sin correo | Revisar SMTP/STARTTLS, contraseña de aplicación, remitente y carpeta de spam; preflight no acredita recepción |
| Cargas bloqueadas | Revisar clamd, socket, firmas y memoria; no omitir análisis ni marcar archivos como limpios manualmente |
| Mapa sin referencias | Revisar ubicación, consentimiento y Geoapify; conservar el listado si el proveedor falla |
| Fallo tras actualizar | Mantener el sitio detenido si hay incompatibilidad; decidir reversión según el esquema aplicado |

Para revertir solo código, comprobar primero que la base sigue siendo compatible. Detener fundacion, conservar el directorio fallido, devolver la versión anterior a /srv/fundacion con su entorno virtual y arrancar. Repetir salud y aceptación. No ejecutar migraciones inversas destructivas para improvisar un rollback. Si hubo cambios de datos incompatibles, recuperar en un destino nuevo según la sección 7 y evaluar con el responsable antes de sustituir producción.

La política provisional config/retention-policy.json está publicada. Su ejecución y los respaldos son manuales; no existe scheduler ni integración automática con Drive. Los respaldos se conservan 90 días según esa política, sujetos a retenciones justificadas; revisar antes de borrar. La gestión de solicitudes corresponde a los administradores activos, con actuación y respuesta registradas.

## 9. Pendientes de cierre institucional

El sitio y el respaldo actual están operativos. Para una entrega formal falta completar la evidencia de aceptación con el evaluador, entregar accesos por canal privado y comprobar la custodia externa de la clave de recuperación. La segunda copia de esa clave corresponde al responsable; no se ha acreditado desde la plataforma.

Asignar responsables nominales y calendario de respaldos, supervisión, restauraciones de ensayo, respuesta de privacidad y renovación de credenciales/certificados. No hay frecuencia automática ni objetivo RPO/RTO aprobado: acordar cuánto dato puede perderse y cuánto tiempo de recuperación es aceptable antes de una operación institucional continua. No inventar compromisos en el informe.

Los dos originales históricos no disponibles son una limitación declarada, no un bloqueo que deba ocultarse. Una nueva carga requiere documento aportado por su titular y revisión normal. Cerrar el informe con esa limitación y con las tareas manuales indicadas; no afirmar recuperación de todos los originales ni certificación de seguridad.

## 10. Documentos y recursos de la entrega

- [Configuración y variables](CONFIGURACION.md).
- [Pruebas y límites de seguridad](VALIDACION_SEGURIDAD_PRO12.md).
- [Plantilla de producción](../.env.example).
- [Nginx del curso](../deploy/nginx-course.conf.example) y [servicio systemd](../deploy/fundacion.service.example).
- [Política de conservación](../config/retention-policy.json).
- [CI de la versión funcional instalada](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47452819184).

Las versiones históricas de esta guía se conservan en Git. Este manual sustituye las instrucciones antiguas de Vercel y las cifras de copias previas; no cambia secretos ni datos del servidor.
