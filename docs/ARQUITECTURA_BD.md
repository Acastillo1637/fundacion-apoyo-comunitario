# Arquitectura de datos y despliegue

PostgreSQL administrado en Supabase fue aprobado como base definitiva el 1 de noviembre de 2026. Esta guía actualiza el estado comprobado al 4 de diciembre; los resultados del ensayo están en [cierre](CIERRE_WEB.md).

## Texto para el informe

La plataforma utiliza PostgreSQL administrado en Supabase como base definitiva. React y Django se ejecutan en el servidor Debian del curso, detrás de Nginx y del proxy HTTPS institucional. La base no se trasladó al servidor web. Django REST Framework accede mediante ORM y psycopg; el navegador consume la API y nunca recibe credenciales de PostgreSQL o de Storage.

La autenticación, contraseñas, roles y autorización por objeto permanecen en Django y django-allauth. Supabase proporciona PostgreSQL y el almacenamiento privado de documentos; no se utiliza Supabase Auth.

Usuarios, perfiles, catálogos, disponibilidad, solicitudes, actividades, invitaciones, participaciones, notificaciones y auditoría se relacionan mediante claves foráneas y restricciones. Las asignaciones utilizan transacciones y bloqueos en PostgreSQL, además de revisiones para evitar sobrescrituras concurrentes. Una recomendación o una aceptación de contacto no asigna por sí sola un cupo.

La conexión publicada utiliza `sslmode=verify-full` y la CA del proveedor para comprobar cifrado, certificado y nombre del servidor. El pool por proceso mantiene entre una y cuatro conexiones; se desactivan cursores de servidor y sentencias preparadas para el pooler por transacciones. La configuración privada de desarrollo se revisa por separado: no debe suponerse que `require` verifica identidad como `verify-full`.

## Distribución de componentes

```mermaid
flowchart LR
    U[Navegador] --> H[Proxy HTTPS del curso]
    H --> N[Nginx en Debian]
    N --> F[React compilado]
    N --> A[Django y Gunicorn en loopback]
    A -->|TLS verify-full| D[(Supabase PostgreSQL)]
    A --> P[Supabase Storage privado]
    A --> C[ClamAV interno]
```

Los PDF e imágenes no se guardan dentro de PostgreSQL. El bucket privado `volunteer-documents` conserva los objetos y la base sus claves, hashes, versiones y estados. Django autoriza el acceso antes de usar la clave privada del proveedor. Un respaldo de PostgreSQL sin esos objetos no permite recuperar los archivos.

## Separación de entornos y recuperación

- **Desarrollo compartido:** `.env.shared` y scripts Windows; comparte actualmente los registros del proyecto con producción. No ejecutar allí pruebas destructivas ni asumir que el almacenamiento local de archivos se comparte por conectar la base.
- **Producción:** `/etc/fundacion/backend.env`, leído por systemd; Nginx, Gunicorn, Gmail SMTP, ClamAV y CA de Supabase comprobados en el ensayo del servidor.
- **Pruebas:** SQLite temporal para comprobaciones locales y PostgreSQL desechable en CI, especialmente para concurrencia. No usan `.env.shared` ni `.env.servidor`.
- **Recuperación:** respaldo cifrado de public y objetos privados, con clave separada. Se verificó una restauración aislada de 50 tablas y tres archivos, con dos originales históricos declarados no disponibles. Esa copia precede a las últimas acciones de ensayo.

Para operación institucional quedan por confirmar responsables, continuidad del hosting académico, separación permanente de desarrollo y datos reales, permisos mínimos y calendario de respaldo/retención. No hay copias, despliegue ni borrado automáticos. Los procedimientos y sus límites están en el [manual técnico](DESPLIEGUE_PRO12.md) y el [estado de entrega](ENTREGA_PRO12.md).
