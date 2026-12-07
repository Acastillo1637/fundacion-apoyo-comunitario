# Fundación Apoyo Comunitario

**Conectamos personas, multiplicamos la ayuda.**

Plataforma de gestión de voluntarios, solicitudes, actividades, documentos, disponibilidad, recomendaciones, invitaciones y participación. Utiliza React/Vite y Django REST Framework. Django administra la autenticación; Supabase proporciona PostgreSQL y almacenamiento privado, sin utilizar Supabase Auth.

## Funcionalidades

- Espacios de voluntario, solicitante, secretaría y administración con permisos en el backend.
- Perfiles, celular, comuna, habilidades, profesiones, disponibilidad y documentos privados.
- Convocatorias, requisitos, cupos por función, asistencia, espera y reemplazos.
- Matching determinista configurable, mapas y distancias aproximadas en línea recta; geocodificación con consentimiento mediante Geoapify.
- WhatsApp por enlaces oficiales y seguimiento manual. Abrir WhatsApp no confirma envío, aceptación ni cupo.
- Recuperación de contraseña, segundo factor, administración de usuarios, notificaciones, privacidad y auditoría.

## Requisitos

Python 3.13 para desarrollo y comprobaciones automatizadas. Node.js 22.22.2 o Node.js 24.15 o superior compatible con el lock. Para producción: Debian, Nginx, Gunicorn, ClamAV y Supabase PostgreSQL/Storage.

## Instalación y ejecución local

Desde la raíz del repositorio:

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
```

Para utilizar PostgreSQL, copiar `config/shared-database.env.example` a `.env.shared` y completar los valores privados. Si el archivo ya existe, conservarlo. Conectar otro equipo no requiere importar datos ni crear otra base.

Primera terminal, backend:

```powershell
powershell -File scripts/start-backend.ps1
```

Segunda terminal, frontend:

```powershell
npm --prefix frontend run dev
```

Acceso: **http://127.0.0.1:5173/**. Django escucha en el puerto 8000 y Vite reenvía las llamadas al backend. Ambos procesos se detienen con `Ctrl+C`. La política del equipo debe permitir la ejecución de los scripts autorizados.

Con `.env.shared`, el inicio no aplica migraciones ni crea roles automáticamente. Para una base nueva o después de revisar una actualización y su respaldo:

```powershell
powershell -File scripts/manage-shared.ps1 migrate --plan
powershell -File scripts/manage-shared.ps1 migrate
powershell -File scripts/manage-shared.ps1 setup_roles
powershell -File scripts/manage-shared.ps1 createsuperuser
```

`createsuperuser` se utiliza para crear la primera cuenta administrativa. Las contraseñas se introducen en el diálogo privado. El registro público no concede privilegios administrativos.

Sin `.env.shared`, el inicio prepara SQLite local, reservado al desarrollo. No reproduce los bloqueos de concurrencia PostgreSQL. Las pruebas requieren una base aislada y nunca deben apuntar a datos operativos.

## Configuración

| Uso | Plantilla o archivo | Carga |
|---|---|---|
| Desarrollo PostgreSQL | `config/shared-database.env.example` → `.env.shared` | Scripts de inicio y administración compartida |
| Desarrollo SQLite aislado | Variables temporales | `scripts/manage-local.ps1` |
| Producción | `.env.example` → archivo privado del servidor | systemd y `scripts/production-manage.py` |

Django no carga archivos `.env` automáticamente. Las plantillas tienen propósitos distintos. Ningún secreto debe llevar prefijo `VITE_`, incorporarse al frontend ni añadirse a Git.

La conexión PostgreSQL no configura por sí sola el almacenamiento: los documentos requieren su bucket privado y las variables correspondientes. En desarrollo, los correos se muestran en la terminal salvo configuración SMTP explícita. La recuperación requiere un remitente operativo. Las cargas de producción requieren ClamAV disponible y actualizado.

## Comprobaciones

```powershell
powershell -File scripts/check-backend.ps1
npm --prefix frontend test
```

El script local utiliza SQLite y omite las pruebas exclusivas de PostgreSQL. GitHub Actions conserva las comprobaciones sobre PostgreSQL aislado, frontend, dependencias y configuración de despliegue.

## Despliegue y operación

El [manual de despliegue y operación](docs/DESPLIEGUE_PRO12.md) contiene instalación en Debian, configuración de producción, HTTPS y proxy, Supabase, almacenamiento privado, correo, mapas, ClamAV, actualizaciones, respaldos y recuperación. Está disponible también en [PDF](docs/entrega/Manual_despliegue_PRO12.pdf) y [Word](docs/entrega/Manual_despliegue_PRO12.docx).

La publicación utiliza un artefacto identificado por commit. Subir cambios a GitHub no actualiza automáticamente el servidor. Credenciales, archivos privados, bases locales y respaldos no forman parte del repositorio.
