# Configuración de entornos

Django lee variables del proceso, no carga archivos `.env` automáticamente. Ninguna clave privada debe llegar al frontend, llevar prefijo `VITE_`, imprimirse en capturas o subirse a Git.

## Elegir la plantilla correcta

| Uso | Plantilla versionada | Archivo privado / lector |
|---|---|---|
| Desarrollo compartido en Windows | `config/shared-database.env.example` | `.env.shared` en la raíz; scripts `load-shared-env.ps1`, inicio y administración compartidos |
| Vercel Django | `.env.example` | Variables privadas del proyecto Django, Root Directory `backend` |
| Vercel React | No usa secretos del backend | Solo `BACKEND_ORIGIN`, origen HTTPS de Django |
| Servidor Linux alternativo | `.env.example` adaptado a `DEPLOYMENT_TARGET=server` | Fuera de la web; systemd o `scripts/production-manage.py --env-file` |
| Local/pruebas aisladas | No requiere archivo privado | `manage-local.ps1` configura SQLite temporalmente; CI configura PostgreSQL desechable |

`.env.example` es la **única plantilla de producción**. No es un archivo de credenciales listo para arrancar y no se debe copiar a `.env.shared`. El lector compartido admite un conjunto acotado de claves y fija DEBUG, URL local y correo de consola; rechaza variables de producción no admitidas.

## Desarrollo compartido

Completar `POSTGRES_HOST`, `POSTGRES_PORT` (6543 pooler transaccional o 5432 sesión), `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_SSLMODE` y `DJANGO_SECRET_KEY`. `GEOAPIFY_API_KEY` es opcional para el cálculo por dirección. El script exige SSL y una clave Django privada de al menos 50 caracteres.

Ambos equipos usan la misma base y clave Django. Si ya existen datos, conservar la clave: firmas, sesiones y secretos 2FA cifrados dependen de ella. El comando para generarla se usa **una sola vez al crear un entorno nuevo**, no para sustituir la clave de una base existente. Consultar [base compartida](BASE_COMPARTIDA.md) antes de importar o migrar.

## Producción

Completar las variables de `.env.example` y ejecutar los controles descritos en [despliegue](DESPLIEGUE_PRO12.md). Los valores vacíos no son credenciales válidas ni una aprobación institucional.

| Variables | Propósito |
|---|---|
| `DEPLOYMENT_TARGET` | `vercel` para funciones; `server` para el servidor tradicional. En Vercel se rechaza almacenamiento en disco local. |
| `DOCUMENT_STORAGE_BACKEND` | `supabase` usa un bucket privado. `filesystem` conserva el comportamiento local/tradicional. No hay cambio automático ni copia implícita de documentos. |
| `SUPABASE_URL`, `SUPABASE_PRIVATE_BUCKET`, `SUPABASE_SERVICE_ROLE_KEY` | Origen HTTPS del proyecto, bucket privado y credencial legacy service_role, solo en Django. Esa clave omite RLS: nunca frontend, chat, logs ni Git. Los permisos por usuario se aplican antes de acceder a Storage. |
| `DJANGO_DEBUG`, `DJANGO_SECRET_KEY` | DEBUG debe ser `false`; clave privada conservada si se mantiene la base actual. |
| `FOUNDATION_NAME` | Nombre institucional; valor predeterminado de la aplicación. |
| `DJANGO_ALLOWED_HOSTS` | Nombres de host explícitos, sin esquema, separados por coma; nunca `*`. |
| `PUBLIC_APP_URL` | Origen HTTPS público, sin usuario/contraseña, ruta, consulta o fragmento. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes HTTPS propios cuando corresponda; no abre CORS. |
| `DJANGO_TRUST_PROXY` | `true` solo detrás del proxy propio que sobrescribe `X-Forwarded-Proto`; backend inaccesible directamente desde internet. |
| `DATABASE_ENGINE` | `postgresql`; Supabase sigue siendo la base definitiva. |
| `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Conexión PostgreSQL del backend, no claves anon/service_role de Supabase Auth. |
| `POSTGRES_SSLMODE`, `POSTGRES_SSLROOTCERT` | Exigir TLS; `verify-full` y CA del proveedor para comprobar identidad. La ruta de CA debe existir en el servidor. |
| `EMAIL_BACKEND` | Backend SMTP en producción; consola en desarrollo. |
| `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD` | Datos del proveedor. Ambos campos de autenticación se completan juntos, salvo relay expresamente autorizado sin autenticación. |
| `EMAIL_USE_TLS`, `EMAIL_USE_SSL` | STARTTLS/587: `true/false`. TLS implícito/465: `false/true`. Nunca ambos activos. |
| `DEFAULT_FROM_EMAIL` | Remitente autorizado real; admite nombre visible. No usar los remitentes de ejemplo. |
| `PRIVATE_DOCUMENT_ROOT` | Ruta absoluta privada y persistente, fuera de frontend/estáticos. Los archivos requieren copia/traslado separado. |
| `CLAMAV_HOST`, `CLAMAV_PORT` | Antivirus accesible internamente; producción no permite omitir el análisis. |
| `GEOAPIFY_API_KEY` | Opcional para calcular referencia por domicilio con autorización; solo backend. Sin clave sigue disponible la referencia manual. |
| `MAP_TILE_URL` | Fondo del mapa; valor predeterminado OpenStreetMap con atribución. |
| `GEOCODING_URL`, `GEOCODING_USER_AGENT` | Búsqueda pública de lugares, independiente de Geoapify. Requiere habilitación administrativa y no admite domicilios particulares. |
| `DATA_RETENTION_NOTICE` | Texto/plazo aprobado por la fundación. No inventar una política para superar el control. |

El wrapper de producción acepta únicamente nombres admitidos, rechaza duplicados y no evalúa comandos ni expansiones de shell. En Linux exige permisos `600` o más restrictivos. No usar `export`, comandos, sustituciones ni continuaciones de línea; usar valores literales `NOMBRE=valor` y comillas completas cuando corresponda. No cambiar la configuración privada existente durante una limpieza del repositorio.

## Herramientas separadas

- `BACKEND_PROXY_TARGET` pertenece al servidor Vite de desarrollo; por defecto apunta a `http://127.0.0.1:8000`. No es una variable de Django ni un secreto para el navegador.
- `RESTORE_POSTGRES_*` pertenece a la restauración sobre una base **nueva y vacía**. No sustituye `POSTGRES_*` ni debe apuntar al destino activo. Ver [recuperación](DESPLIEGUE_PRO12.md#respaldo-y-recuperación-en-windows).
- Los scripts no contratan servicios, inventan credenciales ni envían correos al comprobar configuración. `preflight_production --services` abre las conexiones configuradas, pero no comprueba entrega de correo.


## Gmail con OAuth para recuperación de contraseña

Transporte opcional `accounts.gmail_backend.EmailBackend`: usa Gmail API por HTTPS y el permiso exclusivo `https://www.googleapis.com/auth/gmail.send`. No cambia Django/allauth, contraseñas, roles ni tokens de recuperación. No permite leer la bandeja. No requiere dependencias nuevas. El remitente debe ser el Gmail autorizado (o un alias autorizado por Google).

1. En Google Cloud crear un proyecto y habilitar Gmail API.
2. En Google Auth Platform configurar Branding, correo de soporte y Audience externo. En Testing añadir como usuario de prueba solamente el Gmail remitente, no los voluntarios.
3. En Data Access añadir únicamente `https://www.googleapis.com/auth/gmail.send`.
4. Crear cliente OAuth de tipo Web application. Para la autorización inicial con la herramienta oficial, registrar exactamente `https://developers.google.com/oauthplayground` como URI de redirección.
5. En OAuth Playground, engranaje, activar Use your own OAuth credentials e introducir el ID y secreto del cliente propio. No usar las credenciales predeterminadas del Playground. Solicitar solo gmail.send, autorizar con el Gmail remitente e intercambiar el código. Guardar el refresh token en el entorno privado, sin pegarlo en chats ni capturas. Elegir acceso offline para recibir refresh token. La autorización la realiza personalmente el titular.
6. Completar `.env.servidor` con EMAIL_BACKEND=accounts.gmail_backend.EmailBackend, GMAIL_CLIENT_ID, GMAIL_CLIENT_SECRET, GMAIL_REFRESH_TOKEN y DEFAULT_FROM_EMAIL. No se necesita EMAIL_HOST_PASSWORD. El archivo en el servidor sigue siendo /etc/fundacion/backend.env, root 600.
7. Instalar esta versión del código, transferir la configuración por el canal privado autorizado y reiniciar fundacion. El preflight --services renueva el token sin enviar correos; eso no acredita entrega. Probar recuperación con una cuenta cuyo correo controle el evaluador y comprobar recepción, enlace HTTPS y uso único del enlace. No usar datos de terceros.

En Audience externo con estado Testing, Google expira los refresh tokens a los siete días para este permiso. Para operación estable revisar el paso a Production y los requisitos de verificación de Google; no afirmar que el proyecto está verificado ni ignorar las advertencias del consentimiento. El token también puede revocarse o invalidarse tras cambiar la contraseña de Gmail. Renovar la autorización si ocurre; no volver automáticamente al backend de consola ni afirmar que se envió un correo fallido. La renovación y envío tienen timeout, verifican HTTPS y ocultan errores del proveedor que podrían contener datos sensibles. No se reintenta automáticamente un envío con resultado ambiguo para evitar duplicados.

Fuentes: [OAuth de Google](https://developers.google.com/identity/protocols/oauth2), [envío Gmail API](https://developers.google.com/workspace/gmail/api/guides/sending) y [OAuth Playground](https://developers.google.com/oauthplayground/). La integración está probada con respuestas simuladas; la entrega real queda pendiente hasta que el titular configure y autorice su cuenta.


## Política provisional de conservación aprobada el 04-12-2026

La fuente de los plazos aprobados y del aviso público es config/retention-policy.json. DATA_RETENTION_NOTICE contiene su propiedad notice, en una sola línea. El responsable del proyecto aprobó estos plazos e indicó que no existen convenios que impongan otros plazos. No equivale a una certificación de cumplimiento normativo. Se aplican al tratamiento, no a la validez o elegibilidad documental para el matching.

| Datos | Plazo aprobado | Actuación manual |
|---|---|---|
| Perfil y contacto | Mientras la cuenta esté activa; revisión tras 12 meses sin actividad | Revisar necesidad y estado de la cuenta; no borrar por el solo transcurso de 12 meses |
| Documentos y certificados | Mientras sean necesarios; 90 días desde reemplazo o vencimiento | Eliminar originales/versiones que corresponda, salvo revisión pendiente |
| Participaciones y asistencia | 2 años desde la actividad | Anonimizar conservando estadísticas que no identifiquen personas |
| Invitaciones e intentos de contacto | 1 año | Revisar y eliminar registros que ya no sean necesarios; no hay conversaciones WhatsApp almacenadas |
| Auditoría de seguridad | 1 año | Acceso restringido y depuración autorizada |
| Respaldos | 90 días desde creación | Eliminar copias caducadas en todos los destinos, con autorización y trazabilidad |

Todos los administradores activos reciben las solicitudes. Una persona administradora designada revisa, autoriza y registra cada ejecución. Antes de eliminar o anonimizar, comprobar relaciones, requisitos de auditoría y excepciones; registrar quién actuó, fecha, categorías afectadas y resultado sin duplicar el contenido sensible eliminado. No se puede borrar arbitrariamente filas protegidas por integridad referencial. La baja desactiva acceso y abre revisión de los datos, sin prometer eliminación instantánea de todo el historial.

Una obligación de conservación o investigación justificada suspende la eliminación de los datos afectados, con motivo documentado, acceso limitado y revisión posterior. Los datos eliminados pueden seguir presentes en respaldos hasta su caducidad. Mantener un registro mínimo protegido de eliminaciones pendientes de reaplicación y, antes de volver a operar tras una restauración, reaplicar esas eliminaciones. No restaurar automáticamente cuentas desactivadas por una solicitud.

No se han activado trabajos de borrado, anonimización, desactivación ni rotación automática. La configuración publica los plazos; el cumplimiento operativo requiere asignar responsables y ejecutar revisiones manuales. No se borraron datos existentes para aplicar esta aprobación. Si posteriormente se automatiza, probar primero sobre copia aislada y prever excepciones, integridad y registro de acciones. Los respaldos externos actuales incluyen cinco referencias documentales sin originales; esa limitación permanece independiente de esta política.


## Archivos de entorno conservados para la entrega

En la raíz quedan .env.shared (desarrollo compartido en Windows), .env.servidor (copia privada de configuración del servidor) y .env.example (plantilla pública de producción orientada a Debian). config/shared-database.env.example es la plantilla pública del desarrollo compartido: no es un duplicado de la de producción. .env.vercel se eliminó localmente porque el destino Vercel fue reemplazado por el servidor del curso. No se borraron archivos históricos de respaldo ni configuraciones activas del servidor. Solo las plantillas sin secretos se versionan. Los scripts no cargan .env.servidor automáticamente como configuración de desarrollo.
