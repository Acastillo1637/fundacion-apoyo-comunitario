# Ensayo integral y publicación final

Fundación Apoyo Comunitario, PRO-12. Comprobaciones del 4 al 5 de diciembre de 2026, America/Santiago.

## Versión aceptada

Se integró por avance directo el cambio de Almendra `b6d83691ee52d684154fee7b84c080ba84c575e2`, que conserva la implementación de edición logística y profesiones obligatorias de `084c1ed`. No hubo conflictos ni se sobrescribió el cambio local previo de `.gitignore`.

El [CI 47468114331](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47468114331) aprobó backend, frontend, configuración de despliegue y artefacto de entrega. La versión implementada dispone de 404 pruebas backend y 81 frontend; se comprobaron también concurrencia PostgreSQL, equivalencia del matching optimizado y consultas constantes de los listados.

## Ensayo completo en navegador

Las escrituras se hicieron desde formularios reales en React y Django, sobre **un PostgreSQL local nuevo y aislado**, mediante `http://127.0.0.1:5175`. No se importaron usuarios ni documentos reales de Supabase. Secretaría y administración de este entorno son cuentas ficticias. Se utilizó almacenamiento privado local de desarrollo y un PNG marcado como documento ficticio, sin análisis ClamAV. Esto no acredita títulos ni reproduce un análisis antimalware de producción.

| Paso | Resultado observado |
|---|---|
| 1. Registro y acceso | Camila y Nicolás completaron celular, comuna y consentimientos; cuenta activa y acceso inmediato sin correo de confirmación. |
| 2. Habilidades y profesión | Se guardaron Apoyo logístico y Enfermería; se informó el respaldo de título requerido. |
| 3. Disponibilidad | Se guardaron franjas de mañana y se utilizaron para la actividad. |
| 4. Ubicación | Camila guardó una referencia manual aproximada; Nicolás sin coordenadas no recibió una distancia inventada. No se enviaron domicilios a Geoapify. |
| 5. Documento | Cada voluntario cargó el archivo ficticio desde Mis documentos; quedó pendiente. |
| 6. Revisión | Secretaría abrió el visor y registró la aprobación simulada con observación explícita del ensayo. |
| 7. Convocatoria | Se creó un borrador desde una solicitud aprobada, con fecha futura, mapa, un cupo, habilidad y profesión obligatorias; se abrió desde la web. |
| 8. Matching | Camila apareció elegible, con puntuación 84,3/100 y distancia calculada de 1,4 km en línea recta. Son resultados de la referencia del ensayo, no tiempos de viaje. |
| 9. Mapa | La selección del perfil destacó su tarjeta y referencia. La web publicada conservó marcadores al retirar el filtro de elegibles. |
| 10. WhatsApp | Se abrió el enlace oficial personalizado. Tras recargar continuaban Volver a abrir WhatsApp y Confirmar envío, sin cupo confirmado. |
| 11. Envío y respuesta | Se ejercitaron confirmación de envío y aceptación **simuladas únicamente en la base aislada**. No hubo mensaje externo. Registrar aceptación mantuvo cero titulares confirmados. |
| 12. Cupo | Confirmar participación volvió a validar y dejó un titular. |
| 13. Edición logística | Se cambió el inicio de 10:00 a 11:00 con motivo y confirmación. Se conservó la función, se liberó el cupo y se solicitó nueva aceptación. |
| 14. Reconfirmación | Camila vio el horario y los requisitos actualizados, aceptó nuevamente y volvió a Confirmado. |
| 15. Cancelación | Camila retiró su participación mediante el diálogo; quedó Cancelado y se liberó el cupo. |
| 16. Reemplazo | Secretaría recalculó candidatos e invitó a Nicolás. Él aceptó desde su perfil; quedó un solo titular confirmado, manteniéndose el retiro de Camila. |
| 17. Trazabilidad | El dashboard y el detalle mostraron responsable, fecha, edición de condiciones, invitaciones, aceptación y cambio de horario. |

Las capturas 01–08 corresponden a este ensayo aislado. Las confirmaciones simuladas no se trasladaron a la base compartida ni se presentan como envíos reales.

La captura 04 documenta una repetición de la reconfirmación con Nicolás: se amplió el término a 12:30 y él aceptó nuevamente. Complementa la reprogramación y aceptación de Camila observadas antes del retiro. El estado final del ensayo mantiene un único titular confirmado.

## Migración, respaldo y publicación

1. Se creó y restauró una copia cifrada previa: 50 tablas, tres archivos disponibles, cero ausencias inesperadas y dos originales históricos declarados no disponibles. SHA-256 `84230002b47424d3c73476134229cbe545a8920211217b0713033f41ac134bf0`.
2. Se revisó y aplicó exclusivamente la migración aditiva `activities.0012_eventposition_required_professions_and_more` en Supabase, con TLS `verify-full`. Añade la relación de profesiones obligatorias y la señal de reconfirmación; conserva cuentas y registros existentes.
3. Se descargó el artefacto de CI y se verificaron sus **429 archivos**, commit y manifiesto. SHA-256 del ZIP de aplicación: `c9b7e846508825a8eb31d56031286f703c708febd5e9bedc5cae52070030691c`.
4. Se creó un entorno de ruta estable en `/opt/fundacion/venvs/b6d83691ee52`, enlazado desde `/srv/fundacion/.venv`, usando el lock de producción.
5. La primera preparación utilizó por error el lock de desarrollo y omitió Gunicorn. El control de salud rechazó esa activación y restauró la instalación anterior. Se corrigió instalando `requirements.production.lock`, se comprobó el ejecutable como usuario fundacion y se repitió la activación satisfactoriamente. No se revirtieron datos ni se relajaron protecciones.
6. Se confirmó la versión activa `b6d83691ee52d684154fee7b84c080ba84c575e2`, sin migraciones pendientes, con fundacion, nginx y clamav-daemon activos y preflight de servicios aprobado. La anterior permanece en `/srv/fundacion-before-b6d83691ee52`.
7. El respaldo posterior a la publicación se restauró en otro PostgreSQL temporal: **51 tablas y tres archivos**, cero ausencias inesperadas y dos originales históricos declarados. SHA-256 `fc04de4adb8460dd58407ca344ee339f16ae9b5e780fa381305f311e4ebc14e6`. La clave se guarda separada del archivo cifrado.
8. Se subieron archivo cifrado, comprobante y hash al Drive privado autorizado de contactoapoyocomunitario@gmail.com, carpeta Versión final b6d8369 - 2026-12-05. Se observó acceso general Restringido y se descargó la copia: su SHA-256 coincidió con el original. No se subió recovery.key.

## Comprobaciones posteriores en la web publicada

- Inicio de sesión de la cuenta ficticia de secretaría y carga del dashboard.
- Consulta de El encuentro Maipú y apertura del editor logístico con catálogo de profesiones, **sin guardar cambios en esa convocatoria**.
- Matching sobre Supabase y mapa con el filtro de elegibles desactivado; marcadores visibles y referencias aproximadas.
- Portada, sesión y salud HTTPS: 200. Usuarios y documentos sin sesión: 403. POST de acceso sin CSRF: 403. API con `no-store`. `/.env` cerró la conexión sin entregar contenido.
- Las capturas 09–11 y `seguridad-http.json` acreditan estas comprobaciones posteriores. No se crearon invitaciones ni se aprobaron documentos ficticios en producción durante este ensayo.

## Límites y recepción

El SMTP real y la recuperación con recepción de correo/cambio de contraseña fueron comprobados previamente por el responsable; este ensayo volvió a comprobar la conexión SMTP mediante preflight, sin enviar otro correo ni cambiar contraseñas. Geoapify no se invocó en la base aislada. La restauración no recupera los dos originales históricos ausentes. Los avisos HSTS W005/W021 corresponden al alcance del dominio institucional; no se cambiaron políticas de sus otros subdominios.

No es un pentest externo ni una certificación de cumplimiento. Siguen requiriendo responsables institucionales la custodia separada de claves, continuidad del hosting académico, programación de copias y conservación, y separación permanente de desarrollo y datos operativos. El manual de usuarios 1.2 incorpora las condiciones nuevas; el manual técnico 1.2 incorpora la publicación y el respaldo final comprobados. La recepción institucional se documenta por separado en ACTA_ENTREGA_PRO12.md.

Las [evidencias originales y su manifiesto](evidencias/ensayo-integral-version-final/manifest.json) acompañan la entrega. El ensayo anterior se conserva en [CIERRE_WEB](CIERRE_WEB.md) como registro histórico.
