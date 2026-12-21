
# Fundación Apoyo Comunitario

**Conectamos personas, multiplicamos la ayuda.**

Plataforma web para la gestión de voluntarios, solicitudes, actividades, documentos, disponibilidad, recomendaciones, invitaciones y participaciones.

Proyecto PRO-12 desarrollado por Amaro Castillo y Almendra Valdés, estudiantes de Ingeniería en Ciberseguridad de INACAP.

## Acceso a la plataforma

- [Fundación Apoyo Comunitario](https://apoyo-comunitario.alumnos.itlopez.com/)

## Documentación

La plataforma cuenta con los siguientes manuales:

| Documento | Descripción |
| --- | --- |
| [Manual de usuarios (PDF)](docs/Manual%20de%20Usuarios.pdf) | Guía de uso de la plataforma para voluntarios, solicitantes, secretaría y administradores, con instrucciones y capturas de pantalla. |
| [Manual de despliegue (PDF)](docs/Manual_despliegue_final.pdf) | Guía técnica para la instalación local, despliegue en el servidor, publicación de actualizaciones, verificación y recuperación del servicio. |

## Funcionalidades

- Espacios de voluntario, solicitante, secretaría y administración con permisos controlados desde el backend.
- Gestión de perfiles, celular, comuna, habilidades, profesiones, disponibilidad y documentos privados.
- Gestión de solicitudes, convocatorias, requisitos, cupos por función, asistencia, espera y reemplazos.
- Matching determinista configurable para recomendar candidatos compatibles.
- Mapas y cálculo de distancias aproximadas en línea recta.
- Geocodificación con consentimiento mediante Geoapify.
- Comunicación mediante enlaces oficiales de WhatsApp y seguimiento manual.
- Recuperación de contraseña y autenticación de segundo factor.
- Administración de usuarios, notificaciones, solicitudes de privacidad y auditoría.

Abrir WhatsApp no confirma automáticamente el envío del mensaje, la aceptación de una invitación ni la asignación de un cupo.

## Arquitectura y tecnologías

| Componente | Tecnología |
| --- | --- |
| Frontend | React, Vite y React Router |
| Backend | Python, Django y Django REST Framework |
| Base de datos | PostgreSQL mediante Supabase |
| Almacenamiento de documentos | Supabase Storage privado |
| Autenticación | Django |
| Mapas | Leaflet y OpenStreetMap |
| Geocodificación | Geoapify |
| Servidor | Debian |
| Servidor web | Nginx |
| Servidor de aplicaciones | Gunicorn |
| Antivirus | ClamAV |
| Control de versiones | Git y GitHub |
| Integración continua | GitHub Actions |

Django administra la autenticación de los usuarios. Supabase proporciona PostgreSQL y almacenamiento privado, sin utilizar Supabase Auth.

## Seguridad

La plataforma incorpora los siguientes mecanismos de seguridad:

- Control de acceso basado en roles y permisos.
- Validación de datos desde el frontend y el backend.
- Autenticación de segundo factor (2FA).
- Protección CSRF.
- Almacenamiento privado de documentos.
- Validación y análisis de archivos mediante ClamAV en producción.
- Comunicación mediante HTTPS en producción.
- Gestión de solicitudes de privacidad.
- Registros de auditoría.
- Protección de credenciales mediante variables de entorno.
- Comprobaciones automatizadas de seguridad y dependencias.

Las credenciales, archivos privados, bases de datos locales y respaldos no deben incorporarse al repositorio.

## Requisitos

### Desarrollo local

- Git.
- Python 3.13.
- Node.js 22.22.2 o Node.js 24.15 o superior compatible con el archivo lock.
- npm.
- Visual Studio Code (recomendado).

### Producción

- Debian.
- Nginx.
- Gunicorn.
- ClamAV.
- Supabase PostgreSQL y Storage.

## Instalación y ejecución local

### 1. Clonar el repositorio

```powershell
git clone https://github.com/Acastillo1637/fundacion-apoyo-comunitario.git
cd fundacion-apoyo-comunitario
```

### 2. Instalar las dependencias

Desde la raíz del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock
npm --prefix frontend ci
```

### 3. Configurar la base de datos

Para utilizar PostgreSQL, copiar la plantilla:

```powershell
Copy-Item config/shared-database.env.example .env.shared
```

Completar el archivo `.env.shared` con los valores privados correspondientes.

Si el archivo ya existe, conservarlo y no sobrescribirlo.

Conectar otro equipo a la base de datos compartida no requiere importar datos ni crear otra base.

Sin `.env.shared`, el inicio prepara SQLite local, reservado al desarrollo.

SQLite no reproduce los bloqueos de concurrencia de PostgreSQL.

### 4. Iniciar el backend

En una terminal PowerShell, desde la raíz del repositorio:

```powershell
powershell -File scripts/start-backend.ps1
```

Django escucha en el puerto 8000.

### 5. Iniciar el frontend

En una segunda terminal PowerShell:

```powershell
npm --prefix frontend run dev
```

Acceder a:

http://127.0.0.1:5173/

Vite reenvía las solicitudes al backend.

Ambos procesos se detienen mediante `Ctrl+C`.

La política de ejecución del equipo debe permitir los scripts autorizados.

## Migraciones y administración inicial

Con `.env.shared`, el inicio no aplica migraciones ni crea roles automáticamente.

Para una base nueva autorizada o después de revisar una actualización y su respaldo:

```powershell
powershell -File scripts/manage-shared.ps1 migrate --plan
powershell -File scripts/manage-shared.ps1 migrate
powershell -File scripts/manage-shared.ps1 setup_roles
```

Para crear la primera cuenta administrativa:

```powershell
powershell -File scripts/manage-shared.ps1 createsuperuser
```

Las contraseñas se introducen en el diálogo privado.

El registro público no concede privilegios administrativos.

## Configuración

| Uso | Plantilla o archivo | Carga |
| --- | --- | --- |
| Desarrollo PostgreSQL | `config/shared-database.env.example` → `.env.shared` | Scripts de inicio y administración compartida |
| Desarrollo SQLite aislado | Variables temporales | `scripts/manage-local.ps1` |
| Producción | `.env.example` → archivo privado del servidor | systemd y `scripts/production-manage.py` |

Django no carga archivos `.env` automáticamente. Las plantillas tienen propósitos distintos.

Ningún secreto debe llevar el prefijo `VITE_`, incorporarse al frontend ni añadirse a Git.

La conexión PostgreSQL no configura por sí sola el almacenamiento. Los documentos requieren un bucket privado y las variables correspondientes.

En desarrollo, los correos se muestran en la terminal, salvo configuración SMTP explícita.

La recuperación de contraseña requiere un remitente operativo. Las cargas de producción requieren ClamAV disponible y actualizado.

## Pruebas automatizadas

### Backend

```powershell
powershell -File scripts/check-backend.ps1
```

El script local utiliza SQLite y omite las pruebas exclusivas de PostgreSQL.

### Frontend

```powershell
npm --prefix frontend test
```

### Integración continua

GitHub Actions ejecuta comprobaciones automatizadas relacionadas con:

- Backend sobre PostgreSQL aislado.
- Frontend.
- Dependencias.
- Configuración de despliegue.
- Validación del paquete de entrega.

Los resultados de las ejecuciones pueden consultarse en:

[GitHub Actions](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions)

Las pruebas deben ejecutarse sobre bases de datos aisladas y nunca sobre datos operativos.

## Despliegue y operación

La plataforma utiliza un servidor Debian con Nginx y Gunicorn, conectado a los servicios PostgreSQL y Storage de Supabase.

El procedimiento de instalación, configuración, actualización y recuperación se encuentra documentado en el siguiente archivo:

[Manual de despliegue y operación (PDF)](docs/Manual_despliegue_final.pdf)

La publicación utiliza un artefacto identificado por commit y validado mediante GitHub Actions.

Subir cambios a GitHub no actualiza automáticamente el servidor. La publicación en producción requiere seguir el procedimiento de despliegue documentado.

## Mantención, respaldos y recuperación

Para mantener la continuidad operativa de la plataforma se recomienda:

- Revisar periódicamente las dependencias y actualizaciones de seguridad.
- Supervisar el funcionamiento del servidor y los servicios asociados.
- Realizar respaldos de PostgreSQL y del almacenamiento privado.
- Verificar los respaldos antes de aplicar actualizaciones.
- Conservar las versiones anteriores para facilitar la recuperación.
- Comprobar los permisos y las funcionalidades después de cada publicación.
- Realizar pruebas periódicas de restauración.

Los procedimientos técnicos se encuentran descritos en el manual de despliegue.

## Equipo de desarrollo

**Almond SPA**

- Amaro Castillo.
- Almendra Valdés.

Ingeniería en Ciberseguridad  
INACAP Santiago Centro  
Proyecto Integrado – TIHV43  
Proyecto PRO-12  
2026

---

**Fundación Apoyo Comunitario**

Conectamos personas, multiplicamos la ayuda.
