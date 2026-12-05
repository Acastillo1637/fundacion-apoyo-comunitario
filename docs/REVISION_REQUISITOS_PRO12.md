# Revisión de requisitos y duplicación

Auditoría inicial del 4 de diciembre de 2026 sobre `5818c9b`, actualizada con la implementación posterior de edición logística y profesiones obligatorias. Las cifras históricas de duplicación y CI conservan su versión de origen. Se contrastaron los requerimientos del proyecto con modelos, API, pantallas y pruebas existentes. Una función implementada no implica que todos sus escenarios estén comprobados en producción.

## Resultado

Los flujos principales están integrados: registro y acceso por perfil, solicitudes, actividades, disponibilidad, documentos privados, matching explicado, mapa, invitaciones manuales, cupos, espera, respaldos, asistencia y auditoría. No se puede afirmar que todo el alcance amplio esté cerrado sin límites: la edición logística y las profesiones obligatorias están implementadas, pero su circuito integral ya se comprobó en navegador aislado y se publicó según el [acta final](ENSAYO_INTEGRAL_FINAL.md). Permanecen las limitaciones externas y de operación indicadas en esa acta. También hay decisiones y verificaciones de operación pendientes.

## Matriz de cobertura

| Área del requerimiento | Implementación y evidencia | Resultado y límite |
|---|---|---|
| Identidad y perfiles | Logo oficial, eslogan y espacios de voluntario, solicitante, secretaría y administración; `frontend/src/routing.js`, `backend/accounts/portals.py` | Implementado. Una fundación solicitante usa Solicitante; el equipo interno usa roles administrativos. |
| Registro y recuperación | Registro con celular/comuna y consentimientos, correo único, validadores, recuperación y seguridad de cuenta; `accounts/views.py`, `account_security.py` y pruebas | Implementado según el cambio aprobado: entrar no exige verificar correo. SMTP real fue comprobado en el ensayo anterior. |
| Profesiones y habilidades | Catálogos, Otro oficio, sin carrera universitaria y requisitos documentales mínimos; `volunteers/models.py`, `signals.py`, `views.py` | Implementado como declaración y respaldo documental, no como acreditación automática. El matching exige las profesiones configuradas por función y sus documentos; no interpreta diplomas automáticamente. |
| Disponibilidad y conflictos | Franjas, excepciones y cruce de confirmados, con nueva comprobación al asignar; `activities/participation.py` | Implementado para actividades dentro de un mismo día; no hay franjas que crucen medianoche. |
| Solicitudes | Circuito público y de cuenta solicitante, seguimiento propio, evaluación y relación con actividades; `activities/views.py`, `accounts/requesters.py` | Implementado. Enviar una solicitud no garantiza aprobación ni voluntarios. |
| Crear y gestionar actividades | Borradores, funciones, requisitos, cupos, apertura, cancelación, finalización e historial; `activities/services.py` y `serializers.py` | Implementado: edición logística antes del inicio, funciones estables, motivo, revisión, avisos y reconfirmación. Ensayado en navegador aislado y publicado en b6d8369; véase el acta final. |
| Matching obligatorio y ranking | Cuenta habilitada, profesiones obligatorias y sus títulos, habilidades y documentos exigidos, vigencia, disponibilidad y conflictos; pesos, experiencia relevante y Haversine; `activities/matching.py`, `participation.py`, `matching_snapshot.py` | Implementado y probado. La coordinación decide; puntuación no equivale a cupo ni probabilidad. |
| Mapas y geocodificación | Leaflet/OSM, Geoapify con consentimiento, referencia redondeada, permisos y manejo de fallos; `accounts/geography.py`, `address_geocoding.py`, `frontend/src/maps/` | Implementado. Distancia en línea recta; no se ofrecen rutas ni tiempos, que eran opciones de evaluación y no una integración obligatoria. |
| WhatsApp y seguimiento | Enlaces oficiales, reapertura, confirmación manual separada, estados, responsable y fechas; `activities/contacts.py`, `Contacts.jsx`, `test_whatsapp_delivery.py` | Implementado. No hay envío automático ni prueba de entrega/lectura; es el alcance manual aprobado. |
| Cupos y reemplazos | Confirmación, espera, respaldos, baja y nueva invitación, bloqueos y auditoría; `participation.py`, `test_backups.py`, `test_pro12_concurrency.py` | Implementado; activar un respaldo no confirma automáticamente su cupo. |
| Documentos y resguardo | Tipos dinámicos, versiones, revisión, rechazo, vigencia, ClamAV y Storage privado; `documents/`, `test_safeguarding.py` | Implementado. Los dos originales históricos no disponibles siguen siendo una limitación de datos, no documentos recuperados. |
| Roles y seguridad | Permisos en backend, propiedad, CSRF, sesiones, MFA configurado, límites de intentos/cargas y auditoría; pruebas de gestión, seguridad y archivos | Controles implementados y probados dentro de su alcance. MFA no es obligatorio para todo usuario; no hay certificación ni pentest externo completo. |
| Experiencia y navegación | Rutas por rol, carga, errores, formularios, búsqueda y filtros; pruebas de componentes y capturas del ensayo | Implementado y revisado en escenarios concretos, no en todos los dispositivos ni con evaluación WCAG completa. |
| Pruebas del flujo completo | `activities/test_pro12_flow.py` recorre registro, perfil, documento, revisión, actividad, ranking, datos de mapa, contacto, cupo, cancelación y reemplazo | Prueba integral de API con correo en memoria y análisis sustituido en pruebas. No equivale a automatizar los quince pasos reales en un navegador. |
| CI y paquete | [CI 47465270632](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47465270632), correspondiente a `5818c9b`, aprobado en backend, frontend, deployment y paquete | Verificado. La evidencia detallada de 392 backend / 79 frontend de la limpieza está vinculada a `7d72f44`; no se atribuyen resultados nuevos al servidor. |
| Despliegue y respaldo | Manuales vigentes, CA, salud, SMTP, almacenamiento privado y restauración aislada documentados | Preparado y publicado según el ensayo. Actualizar código, respaldo final, custodia y recepción siguen separados de modificar GitHub. |

## Límites que deben presentarse claramente

### Edición logística y profesión por función: incorporación posterior

El [nuevo circuito](EDICION_CONVOCATORIAS.md) permite reprogramar o modificar condiciones de convocatorias abiertas antes del inicio, conservando funciones y participantes. Los cupos anteriores se liberan y las personas invitadas o confirmadas deben aceptar nuevamente; las confirmaciones vuelven a comprobar requisitos, disponibilidad y capacidad. La ubicación independiente aplica la misma regla.

`EventPosition.required_professions` incorpora profesiones excluyentes y documentos heredados tanto en el matching optimizado PostgreSQL como en la confirmación. La selección es explícita: no se deducen profesiones por nombre de función ni se interpreta un diploma. Los respaldos deben revisarse y corresponder a la carrera declarada.

Estos cambios llevan una migración aditiva `activities.0012`. La migración ya se aplicó y la versión b6d8369 quedó publicada. El [acta final](ENSAYO_INTEGRAL_FINAL.md) distingue el circuito de escritura en navegador aislado de las consultas realizadas en producción; el manual de usuarios se actualizó a 1.2.

### Aceptación de navegador y operación

El ensayo integral posterior ejecutó el circuito de escritura en navegador sobre PostgreSQL aislado, con dos voluntarios registrados, documentos ficticios, convocatoria, matching, contacto simulado, cupo, edición, reconfirmación, retiro y reemplazo. En producción se verificaron acceso y funciones desplegadas sin trasladar esos datos. No se acreditan envíos reales de WhatsApp.

Se confirmaron versión instalada final y respaldo posterior restaurado. Antes de recepción institucional siguen pendientes la custodia externa separada de la clave, responsables y continuidad del hosting. La separación permanente de desarrollo y datos reales sigue siendo una tarea para operación institucional. Ver [estado de entrega](ENTREGA_PRO12.md).

## Revisión de código duplicado

Se analizaron 82 archivos Python de aplicación, excluyendo pruebas y migraciones, y 39 archivos JavaScript/JSX de aplicación. La comparación estructural examinó 95 funciones Python y 75 funciones JavaScript con al menos cuatro instrucciones y ocho líneas. No encontró cuerpos idénticos dentro de ese conjunto. No es un detector de toda similitud ni prueba que no existan fragmentos cortos repetidos.

El inventario de archivos versionados de más de 100 bytes detectó solo la copia del logo entre Django y Vite, necesaria para sus respectivos recursos estáticos. Archivos vacíos de paquetes, migraciones reproducibles y validaciones diferentes de frontend/backend no se eliminan por parecer similares. No se hizo una refactorización sin una duplicación concreta que la justificara.

El [resultado estructural guardado](evidencias/validacion-entrega-2026-12-04/duplicacion.json) registra conteos, método y coincidencias.

## Acceso y comprobación pública

Durante esta revisión respondieron 200 por HTTPS la portada, `/api/health/live/`, `/api/health/ready/` y Guacamole. Son comprobaciones sin sesión; no identifican el commit instalado ni sustituyen una revisión funcional por rol.

[Resultado de acceso público](evidencias/validacion-entrega-2026-12-04/acceso-publico.json).

- **Web publicada:** https://apoyo-comunitario.alumnos.itlopez.com
- **Administración del servidor:** https://aula.alumnos.itlopez.com, conexión SSH del proyecto. La terminal permite revisar `/srv/fundacion` y los servicios; no hay SSH público ni se necesita VPN.
