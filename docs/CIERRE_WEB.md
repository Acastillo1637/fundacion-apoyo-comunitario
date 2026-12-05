# Ensayo final de entrega — 4 de diciembre de 2026

> Registro histórico de la versión 555bd4f8cda6. El [ensayo integral y publicación posterior](ENSAYO_INTEGRAL_FINAL.md) identifica la versión final b6d8369. Los resultados siguientes conservan su alcance y fecha originales.

> Registro histórico de la versión 555bd4f8cda6. El [ensayo integral y publicación posterior](ENSAYO_INTEGRAL_FINAL.md) identifica la versión final b6d8369. Los resultados siguientes conservan su alcance y fecha originales.

Sitio: https://apoyo-comunitario.alumnos.itlopez.com. Resultado: recorrido satisfactorio de los cuatro perfiles, matching y controles comprobados, con las observaciones de alcance e incidencia de ensayo indicadas aquí. No es un pentest externo ni una certificación normativa.

Código funcional final instalado: `555bd4f8cda6`. [CI 47456948747](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47456948747): 392 pruebas backend PostgreSQL, 81 frontend, compilación, auditorías y paquete aprobados. Los últimos cambios documentales pueden tener otro commit sin cambiar la versión funcional publicada.

## Alcance y resultados observados

| Comprobación | Resultado y evidencia |
|---|---|
| Portada y acceso | Identidad y navegación publicadas, capturas 01 y 02. |
| Voluntario | Inicio y cierre de sesión; panel propio y convocatoria con postulación disponible, 03 y 04. No se postuló desde esta sesión. |
| Solicitante | Panel de entidad y tres solicitudes propias aprobadas; seguimiento y actividades relacionadas consultados, 05. |
| Secretaría | Panel con convocatoria vigente, cupos y acceso a matching, 06. |
| Matching y mapa | 18 candidatos elegibles; al retirar filtro, 23 perfiles en el conjunto y marcadores conservados, 07 y 08. Un perfil sin ubicación se informa sin inventar coordenadas; el mapa muestra la página actual. |
| Ranking | Puntuación, afinidad y distancia expresamente en línea recta; vista previa personalizada para Camila, 09. No se interpretan como probabilidad o ruta. |
| Contacto manual | Reapertura y Confirmar envío habilitados al recargar antes de la incidencia de ensayo; se presenta confirmación explícita. Corrección posterior documentada en 10. |
| Administración | Panel propio, pesos 60/15/25 y suma 100; búsqueda de usuario ficticio por correo, 11–13. No se cambiaron roles, pesos ni se descargó la base. |
| Registro | Celular y comuna obligatorios; escribir ren sugiere Renca y otras coincidencias del catálogo. Vista móvil comprobada a 390 × 844, documento de 375 px sin desbordamiento, 14 y 15. No se creó una cuenta en producción. |
| Seguridad HTTP | Salud y sesión pública 200; usuarios/documentos anónimos 403; ingreso POST sin token CSRF 403. /.env cerró la conexión sin entregar contenido, no devolvió 403. API con no-store, 16 y seguridad-http.json. |
| Auditoría corregida | Acciones automáticas identificadas como Sistema, con descripciones comprensibles, 17. |
| Publicación final | 390 archivos de manifiesto verificados, sin migraciones pendientes; preflight sin errores y salud HTTPS 200, 18 y despliegue.json. |

Las capturas originales y sus huellas están en [el manifiesto](evidencias/ensayo-final-2026-12-04/manifest.json). Se conservan 18 JPEG originales sin rediseñar ni recrear pantallas. Contienen cuentas ficticias del proyecto; no incluyen contraseñas, tokens, teléfonos ni domicilios particulares. Los mapas son referencias aproximadas, no direcciones privadas.

## Pruebas automáticas complementarias

Se repitieron doce pruebas enfocadas de workspaces y del circuito integral de API sobre una base SQLite temporal: [salida de ejecución](evidencias/ensayo-final-2026-12-04/pruebas-api.txt). El circuito cubre registro, acceso, habilidades, disponibilidad, ubicación, carga y revisión documental, creación de actividad, matching, preparación de enlace WhatsApp, confirmación manual, aceptación, cupo, cancelación y reemplazo. Utiliza datos ficticios, correo en memoria y análisis documental sustituido de forma controlada en pruebas. No acredita un envío externo ni un análisis ClamAV real de esos archivos.

CI ejecutó la suite completa en PostgreSQL aislado, incluidas las pruebas concurrentes. El [resumen de CI](evidencias/ensayo-final-2026-12-04/ci-resultados.json) conserva los conteos y resultados de auditoría por trabajo; un booleano de npm en el trabajo backend, o de pip en frontend, no corresponde a una auditoría ejecutada allí.

Las solicitudes HTTP se comprobaron desde el servidor contra su dominio HTTPS, sin sesión. No constituyen un escaneo externo independiente. La primera ejecución se interrumpió por el cierre de conexión de /.env; la repetición registró ese rechazo explícitamente y completó las siete comprobaciones.

## Hallazgo corregido e incidencia del ensayo

El dashboard identificaba como Portal público cualquier acción sin usuario, incluidas finalizaciones automáticas y mantenimiento documental. Se corrigió la presentación: los dos eventos anónimos de solicitudes conservan Portal público; el resto sin actor se muestra como Sistema y los eventos autenticados conservan su responsable. Se añadió regresión de API, se ejecutó CI y se publicó el paquete aprobado. No se editaron registros históricos para cambiar su autor.

Durante la interacción con Confirmar envío se registró una confirmación manual en el contacto ficticio de Camila Ignacia Rojas Fuentes, sin haber enviado WhatsApp. Se canceló el seguimiento con una nota explícita de ensayo que aclara que no acredita envío real. El historial conserva tanto la confirmación como la corrección; la participación asociada quedó cancelada y no se asignó un cupo confirmado. Captura 10. No se borró auditoría ni se afirmó entrega o lectura. Las demás comprobaciones de gestión fueron consultas, navegación y sesiones.

## Límites y guion de exposición

No se enviaron mensajes reales ni se cambiaron contraseñas durante este ensayo. La recuperación Gmail había sido comprobada previamente por el titular, con recepción y cambio satisfactorios el 4 de diciembre; no se repitió aquí. El respaldo cifrado y la restauración de 50 tablas y tres archivos son evidencias previas del mismo día, anteriores a este ensayo: dos originales históricos siguen declarados no disponibles. No se presenta ese respaldo anterior como una copia de las nuevas acciones de ensayo.

El preflight final conserva W005/W021 por HSTS de subdominios/preload del dominio institucional. No se rebajó TLS, CSRF ni el bloqueo de antivirus. La revisión visual cubre escenarios concretos; no todos los dispositivos, todos los botones destructivos ni conformidad WCAG.

Para exponer sin alterar datos:

1. Mostrar portada, registro con celular y comunas obligatorios y acceso del voluntario.
2. Mostrar panel y oportunidades; explicar que postular no confirma cupo.
3. Entrar como solicitante y revisar únicamente sus solicitudes.
4. Entrar como secretaría, seleccionar una convocatoria vigente y ejecutar matching.
5. Comparar filtro de elegibles y mapa; explicar puntuación y distancia en línea recta.
6. Mostrar vista previa y seguimiento WhatsApp. No confirmar un envío que no se realizó; usar pruebas aisladas para representar aceptación, cupos y reemplazos.
7. Entrar como administrador y mostrar pesos, búsqueda de usuarios y auditoría; cerrar sesión.
8. Presentar informe, CI, manual de despliegue y evidencia del respaldo con sus limitaciones.

La convocatoria utilizada fue El encuentro Maipú, del 5 de diciembre de 2026. Si la exposición es posterior, seleccionar o crear desde la web una actividad futura autorizada; no cambiar fechas históricas con participantes para aparentar vigencia. Los accesos se entregan por canal privado, fuera del paquete de evidencias.

## Archivos para entregar

- [Informe PDF](entrega/Informe_ensayo_final_PRO12.pdf).
- [Paquete de evidencias y manual](entrega/Evidencias_entrega_PRO12.zip).
- [Manual de despliegue](DESPLIEGUE_PRO12.md).

---

> Registro histórico del cierre del commit `4499c75`. Las cifras corresponden a esa ejecución; consultar [validación vigente](VALIDACION_SEGURIDAD_PRO12.md) para el estado posterior.

# Cierre de revisión web — 21-11-2026

## Diagnóstico y cambios realizados

La auditoría encontró los módulos principales integrados: cuentas por rol, solicitudes, actividades, documentos, requisitos, participación, matching, mapa, ubicación, WhatsApp manual y trazabilidad. No se reconstruyó la aplicación.

Se cerraron estas carencias de uso:

- Solicitudes y convocatorias: búsqueda en todo el conjunto autorizado antes de paginar, estado y fecha; filtros desde operaciones, matching y participantes. Búsqueda de actividades por título/comuna y solicitudes por contacto/entidad/comuna. No se consulta mientras se escribe: el usuario pulsa Buscar. Al cambiar los filtros vuelve a la primera página.
- Notificaciones: acceso a todo el historial por páginas de 30, filtro de avisos sin leer, lectura individual y lectura global. Antes solo se podían consultar los últimos 30. El contador de pendientes sigue siendo global; no se confunde con los avisos de la página. El endpoint obtiene los totales mediante funciones de ventana, manteniendo una sola consulta en la primera página. Una página vacía fuera de rango consulta los totales para permitir volver a una página válida.
- Permisos de avisos: el ID que se marca como leído debe pertenecer a la sesión. Un ID ajeno devuelve 404 y no cambia su lectura. No se aceptan propietario ni campos adicionales.
- Carga: se descartan respuestas anteriores a otra búsqueda o página, se presentan estados de actualización y resultados vacíos; un error permite reintentar. Los filtros forman parte de la clave de lectura temporal existente. El matching limpia la página anterior mientras actualiza candidatos.
- Confirmaciones al rechazar solicitudes, cancelar/finalizar actividades y retirar/cancelar participaciones. La edición pública refresca también la lista.
- WhatsApp: aviso de rondas vencidas y desactivación de acciones que el backend rechazaría hasta iniciar otra ronda. Estado de preparación para evitar dobles pulsaciones del contacto general. No se enviaron mensajes.
- Adaptación móvil de los filtros, con controles de ancho completo en pantallas estrechas.

No se cambiaron requisitos de elegibilidad, permisos, cupos, contraseñas, roles ni datos de Supabase. No hay migraciones nuevas.

## Verificaciones

- 315 pruebas backend satisfactorias sobre PostgreSQL local aislado, incluidas concurrencia, aislamiento entre usuarios, filtros y archivo de notificaciones. Cero omisiones en esa ejecución.
- 55 pruebas frontend satisfactorias: navegación, autenticación, formularios, datos API, filtros, vencimiento de contacto, páginas de avisos, lectura individual y recuperación de errores.
- Compilación de producción Vite correcta; comprobación de Django y detección de migraciones sin problemas.
- Auditorías npm y pip-audit del lock de desarrollo sin vulnerabilidades conocidas al consultar el 21-11-2026. CI comprueba además el lock de producción en Linux. Esto no equivale a un pentest ni garantiza ausencia de vulnerabilidades.
- Navegador sobre servidores 8001/5174 y PostgreSQL aislados: login de prueba existente, cambio de espacio, búsqueda sin resultados y con resultados, filtros de eventos, matching con distancias y mapa, segunda página de 35 avisos ficticios y lectura individual con actualización del contador 35→34.
- En 390×844, navegación móvil y filtros sin desbordamiento horizontal: ancho del documento 375 px con viewport de 390 px. Se restableció el viewport al terminar. No se modificaron los servidores habituales ni se probaron con cuentas reales.

Evidencias de datos exclusivamente ficticios: [filtros escritorio](evidencias/historico-2026-11/cierre-filtros-escritorio.jpg), [filtros móvil](evidencias/historico-2026-11/cierre-filtros-movil.jpg) y [notificaciones antiguas](evidencias/historico-2026-11/cierre-notificaciones.jpg).

## Para probar esta versión

Reinicia Django y Vite desde los scripts habituales. No necesitas otra base ni importar datos. La base definitiva sigue siendo Supabase PostgreSQL.

1. Secretaría: Solicitudes y eventos → Buscar, Estado y Fecha. Prueba Limpiar filtros y vuelve a abrir una ficha.
2. Matching o Participantes: filtra la convocatoria antes de abrirla; después se mantienen los flujos de candidatos, mapa, invitaciones, participación y asistencia.
3. Cualquier rol: Notificaciones → Mostrar solo sin leer, Marcar leída y Siguiente/Anterior si hay más de 30 avisos propios.
4. Una ronda WhatsApp vencida exige Nueva ronda de contacto con justificación. Abrir WhatsApp sigue siendo solo un intento, nunca envío o entrega automáticos.

## Límites antes de publicación

La aplicación local y sus flujos comprobados están integrados. La publicación en internet todavía requiere el hosting real con dominio/HTTPS, SMTP para entrega de correos, antivirus y almacenamiento privado de producción, copias externas y política institucional de conservación. Compartir PostgreSQL no comparte por sí solo los archivos privados entre equipos.

Las modificaciones logísticas de una convocatoria publicada (horarios, funciones, cupos y requisitos con participantes vinculados) no tienen un flujo general de reconfirmación; se conservan las restricciones actuales para proteger asignaciones. Sí existen edición de borradores, cambios públicos auditados y actualización autorizada de ubicación. No se implementó borrado automático de expedientes ni se eligió un plazo institucional sin aprobación.

Estos requisitos externos y decisiones pendientes se conservan explícitos en [despliegue](DESPLIEGUE_PRO12.md) y [seguridad](VALIDACION_SEGURIDAD_PRO12.md). No se declara despliegue realizado, entrega de correo verificada, cumplimiento legal o ausencia total de errores.

## Cierre del acceso local — 28-11-2026

Se completó la corrección que había quedado sin publicar: el origen local de Vite en el puerto 5174 ya pasa la validación CSRF, igual que 5173, cuando DEBUG está activado. La lista de producción permanece explícita y no incorpora estos orígenes. Los archivos de ejemplo aclaran la separación entre desarrollo compartido y hosting. No se modifican usuarios, contraseñas, consentimientos ni datos de Supabase; no hay migraciones nuevas. El detalle y las pruebas de rechazo se documentan en [navegación y seguridad](NAVEGACION_SEGURIDAD.md).

Validación de este cierre: 44 pruebas de autenticación, seguridad y CSRF aprobadas en base local aislada; 75 pruebas frontend aprobadas; compilación Vite correcta; 21 documentos Markdown sin enlaces locales rotos. La auditoría integral previa de 356 pruebas PostgreSQL se conserva como evidencia anterior y no se presenta como una nueva ejecución de esta corrección.
