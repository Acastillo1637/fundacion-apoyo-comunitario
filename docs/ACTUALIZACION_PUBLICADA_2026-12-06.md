# Registro de la publicación f48ec7a

Fundación Apoyo Comunitario · PRO-12 · 6 de diciembre de 2026, America/Santiago.

Registro histórico de f48ec7a. La versión posterior f8bbec5 y los manuales vigentes se identifican en [Publicación de rendimiento](PUBLICACION_RENDIMIENTO_2026-12-06.md); las evidencias originales de este registro no se alteraron.

Referencia funcional publicada: **f48ec7ae80df7681189ba416997843a1352ace4d**. Sitio: [Fundación Apoyo Comunitario](https://apoyo-comunitario.alumnos.itlopez.com). Este registro complementa el ensayo integral anterior; no cambia sus resultados ni acredita una nueva ejecución de todos los circuitos de escritura.

## Cambios que documentan los manuales

| Cambio | Comportamiento vigente |
|---|---|
| Avisos | Los avisos transitorios utilizan un diálogo centrado, con variante de error, éxito o información. Los errores indican «Revisa la información» y permiten cerrar con Aceptar o Escape para corregir el formulario. |
| Orden de convocatorias | Las vigentes se muestran primero; las pasadas, finalizadas y canceladas quedan al final, antes de aplicar la paginación. |
| Finalización por horario | Al consultar el listado autorizado, las convocatorias abiertas cuyo término ya pasó se finalizan con trazabilidad. No es un proceso programado en segundo plano ni modifica asistencia. |
| Matching cerrado | Encontrar candidatos queda deshabilitado; la ruta directa informa «Convocatoria cerrada». La API rechaza la consulta con HTTP 409, sin devolver perfiles, incluso sin el filtro de elegibles. |
| Paginación | Primera, Anterior, Página X de Y, Siguiente y Última. Se deshabilitan los extremos que no tienen destino. El mapa representa la página actual de candidatos. |
| Habilidades | Catálogo de 37 habilidades activas en seis categorías, buscador y filtro de selección. Los requisitos documentales se mantienen. |
| Programación | 24 actividades distribuidas en 12 meses, desde diciembre de 2026 hasta noviembre de 2027. Sus referencias comunales no acreditan sedes reservadas, alianzas ni compromisos externos. |

## Resultados conservados

La [ejecución de CI 47673420727](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47673420727) corresponde al commit indicado y finalizó correctamente. Sus trabajos backend, frontend, deployment y paquete de entrega están aprobados. Los registros de CI indican **436 pruebas backend** y **95 frontend**. El [resultado archivado](evidencias/publicacion-2026-12-06-f48ec7a/ci-resultados.json) conserva el commit, enlaces y resúmenes extraídos de sus logs.

| Evidencia | Alcance y resultado |
|---|---|
| [Matching API](evidencias/publicacion-2026-12-06-f48ec7a/matching-api.json) | Finalizada y cancelada, con eligible_only=0 y 1: cuatro respuestas 409, sin candidatos; sesión de prueba cerrada. |
| [Comprobaciones HTTP](evidencias/publicacion-2026-12-06-f48ec7a/seguridad-http.json) | Portada y salud 200; usuarios/documentos anónimos 403; login sin CSRF 403; archivo .env no expuesto; respuestas de API sin almacenamiento en caché. |
| [Aviso centrado](evidencias/publicacion-2026-12-06-f48ec7a/01-aviso-centrado.jpg) | Error de acceso con cuenta inexistente de verificación; no contiene contraseña visible. |
| [Convocatorias vigentes](evidencias/publicacion-2026-12-06-f48ec7a/02-convocatorias-vigentes.jpg) | Listado publicado con programación futura al inicio. |
| [Cierre y paginación](evidencias/publicacion-2026-12-06-f48ec7a/03-cierre-y-paginacion.jpg) | Actividad finalizada, botón deshabilitado y Página 2 de 2 con controles de extremos. |
| [Habilidades](evidencias/publicacion-2026-12-06-f48ec7a/04-habilidades-categorias.jpg) | Buscador, filtro de selección y categorías en el perfil del voluntario. |

Las capturas se obtuvieron de la web publicada el 6 de diciembre, con cuentas de prueba autorizadas y sin modificar registros de negocio. El [registro de capturas](evidencias/publicacion-2026-12-06-f48ec7a/capturas.json) identifica URL, hora UTC y SHA-256. El [manifiesto del conjunto](evidencias/publicacion-2026-12-06-f48ec7a/manifest.json) permite verificar su integridad.

La publicación previa de este commit verificó 481 archivos del artefacto y no requirió nuevas migraciones. Esta actualización documental no vuelve a desplegar código ni ejecuta migraciones. No se enviaron invitaciones, crearon participaciones ni cargaron documentos para estas capturas.

## Documentos y límites

Los manuales de esa actualización fueron [usuarios 1.4](MANUAL_USUARIOS.md) y [despliegue 1.3](DESPLIEGUE_PRO12.md). Sus copias para entregar están en [el índice de entrega](ENTREGA_PRO12.md), junto con el paquete documental regenerado.

El [ensayo integral](ENSAYO_INTEGRAL_FINAL.md), el informe PDF y el acta conservan su fecha y alcance histórico. No se reetiquetaron los respaldos anteriores como copias posteriores a f48ec7a. La custodia externa, las firmas y las decisiones institucionales del acta siguen requiriendo registro del responsable. Estas comprobaciones puntuales no equivalen a una auditoría completa de seguridad, rendimiento o accesibilidad.
