# Documentación del proyecto

Las instrucciones para iniciar están en el [README principal](../README.md). Estas son las fuentes principales por tema; los informes de una entrega concreta no reemplazan las guías vigentes.

La [entrega vigente](ENTREGA_PRO12.md) reúne los manuales; el [acta de entrega](ACTA_ENTREGA_PRO12.md) identifica las decisiones institucionales pendientes.

## Guías vigentes

Preparación y comprobaciones de evaluación: [concurrencia y carga EVA3](EVA3_CONCURRENCIA_CARGA.md).

La [revisión de requisitos y duplicación](REVISION_REQUISITOS_PRO12.md) reúne evidencia por módulo, límites funcionales y comprobaciones del acceso público.

| Tema | Guía |
|---|---|
| Variables de entorno y plantillas | [Configuración](CONFIGURACION.md) |
| Conectar ambos equipos a Supabase | [Base compartida](BASE_COMPARTIDA.md) |
| Decisión de base definitiva y texto para el informe | [Arquitectura de datos](ARQUITECTURA_BD.md) |
| Usuarios, roles y administración web | [Usuarios](USUARIOS.md) |
| Acceso sin confirmación de correo y sus riesgos | [Registro](REGISTRO_SIN_VERIFICACION.md) |
| Rutas, menú y seguridad de cuenta | [Navegación y seguridad](NAVEGACION_SEGURIDAD.md) |
| Habilidades, profesiones y disponibilidad | [Voluntarios](VOLUNTARIOS.md) |
| Catálogo por categorías y programación de presentación | [Programación comunitaria](PROGRAMACION_COMUNITARIA.md) |
| Documentos, revisión y almacenamiento privado | [Documentos](DOCUMENTOS.md) |
| Solicitudes y convocatorias | [Actividades](ACTIVIDADES.md) |
| Cambiar condiciones, reconfirmación y profesiones obligatorias | [Edición de convocatorias](EDICION_CONVOCATORIAS.md) |
| Postulaciones, cupos, espera, respaldos y asistencia | [Participación](PARTICIPACION.md) |
| Ranking, mapas y seguimiento WhatsApp | [Matching](MATCHING_MAPAS_WHATSAPP.md) |
| Cálculo de referencia por domicilio con consentimiento | [Geoapify](GEOCODIFICACION_DOMICILIOS.md) |
| Endpoints incorporados a PRO-12 | [API](API_PRO12.md) |
| Paquete, hosting, copias y recuperación | [Despliegue](DESPLIEGUE_PRO12.md) |
| Pruebas y límites de seguridad | [Validación](VALIDACION_SEGURIDAD_PRO12.md) |
| Optimizaciones y mediciones | [Rendimiento](RENDIMIENTO.md) |
| Usuarios y convocatorias ficticias | [Datos de demostración](DATOS_DEMO.md) |

La [publicación de rendimiento del 06-12-2026](PUBLICACION_RENDIMIENTO_2026-12-06.md) identifica f8bbec5, CI aprobado, compresión y controles HTTP finales. El [registro anterior de f48ec7a](ACTUALIZACION_PUBLICADA_2026-12-06.md) conserva las capturas de los recorridos que no cambiaron.

## Registros históricos y evidencias

- [Ensayo integral y publicación final](ENSAYO_INTEGRAL_FINAL.md): versión b6d8369, migración 0012, circuito completo en navegador aislado y comprobaciones posteriores en producción.

- [Auditoría inicial PRO-12](AUDITORIA_PRO12.md): diagnóstico y decisiones de esa etapa.
- [Ensayo final y cierre web](CIERRE_WEB.md): evidencia del 04-12-2026 y registro histórico de la revisión del 21-11-2026.
- Las imágenes de `evidencias/` muestran datos ficticios. Una revisión visual puntual no acredita todos los dispositivos ni una evaluación WCAG completa.

## Criterio de limpieza

Se consolidaron las dos plantillas de producción en `.env.example`, y las guías de preparación/despliegue en `DESPLIEGUE_PRO12.md`. El estado funcional se resume en el README principal; se retiró su copia en `IMPLEMENTACION.md`.

Las copias exactas que sí requiere la arquitectura se conservan: `__init__.py` de paquetes/migraciones, bases de plantillas que allauth busca por rutas distintas y el logo servido separadamente por Vite y Django. Los locks, migraciones, documentos privados y respaldos no son duplicados eliminables.

## Manual para entregar

[Manual de usuarios por perfil](MANUAL_USUARIOS.md) y [copia PDF para entregar](entrega/Manual_usuarios_PRO12.pdf), versión 1.5: 24 páginas con identidad institucional, índice enlazado, instrucciones breves y capturas ampliadas. Actualiza los paneles separados, las habilidades por categoría, los avisos centrados, el cierre de convocatorias y la paginación, según la versión publicada f8bbec5 del 06-12-2026 y explica cómo actuar mientras se actualizan los datos. Incluye voluntario, solicitante, secretaría y administrador, además de la operación de la fundación y los aspectos por confirmar para la entrega institucional.

[Manual de despliegue y operación en Word](entrega/Manual_despliegue_PRO12.docx) y [copia PDF](entrega/Manual_despliegue_PRO12.pdf), edición 1.4 de 23 páginas, con diseño institucional, índice enlazado, comandos por entorno y comprobaciones de cada etapa. Su fuente vigente es [DESPLIEGUE_PRO12.md](DESPLIEGUE_PRO12.md). Las copias no contienen credenciales; incluyen instalación, actualización, respaldo, recuperación y verificación del manifiesto del artefacto.

La entrega de aceptación incluye [informe del ensayo](entrega/Informe_ensayo_final_PRO12.pdf), [paquete de evidencias](entrega/Evidencias_entrega_PRO12.zip) y [manifiesto de capturas](evidencias/ensayo-final-2026-12-04/manifest.json).

El ZIP se regeneró con el manual de usuarios 1.5 y el manual técnico 1.4, las guías y las evidencias fechadas; se retiraron las ediciones antiguas de su contenido. MANIFEST.json verifica los archivos incluidos y el .zip.sha256 identifica el paquete. Puede reproducirse con `python scripts/build-delivery.py`. Las versiones anteriores del paquete quedan en Git; las capturas y los resultados históricos no se alteran para aparentar nuevas verificaciones.

Consulta el [estado de entrega](ENTREGA_PRO12.md) para distinguir documentación, versión observada en el servidor y tareas de recepción aún abiertas.
