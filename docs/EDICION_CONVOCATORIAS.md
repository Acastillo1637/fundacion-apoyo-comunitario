# Edición de convocatorias y profesiones obligatorias

Implementación del 4 de diciembre de 2026. Estos cambios requieren la migración `activities.0012`; su incorporación al repositorio no actualiza el servidor automáticamente. El [ensayo integral y la publicación final](ENSAYO_INTEGRAL_FINAL.md) ya comprobaron esta incorporación y la aplicación de la migración.

## Uso por secretaría o coordinación

1. Abre **Solicitudes y eventos → Eventos → Ver detalle** de una convocatoria abierta que todavía no comienza.
2. Para corregir únicamente título, descripción o notas, utiliza **Editar información publicada**. Esa operación conserva las confirmaciones existentes.
3. Para cambiar fecha, horario, ubicación, modalidad, funciones, cupos o requisitos, utiliza **Editar condiciones y solicitar reconfirmación**.
4. Conserva las funciones existentes: puedes cambiar sus condiciones y agregar funciones nuevas. No se eliminan funciones con historial ni se trasladan participantes silenciosamente entre ellas.
5. En cada función puedes marcar **Profesiones obligatorias**. La persona debe declarar todas las seleccionadas y tener aprobados y vigentes los documentos asociados. Si no marcas ninguna, no se exige una profesión específica.
6. Escribe el motivo, revisa el aviso y confirma el cambio. Una revisión desactualizada devuelve un conflicto; recarga el detalle antes de repetir.

## Efecto sobre participantes e invitaciones

- Los registros de participación conservan su identificador, función y condición de titular o respaldo.
- Las participaciones confirmadas y las invitaciones anteriores pasan a una nueva invitación pendiente de aceptación. **Se liberan los cupos previamente confirmados**; no hay reserva automática.
- El nuevo plazo vence en 48 horas o al inicio actualizado de la actividad, lo que ocurra primero.
- Postulaciones y lista de espera conservan su estado. No hay aceptación ni asignación automática por editar.
- El voluntario recibe un aviso y ve la necesidad de reconfirmar, el horario y los requisitos actuales en **Mis participaciones e invitaciones**. Al aceptar se vuelven a comprobar disponibilidad, cruces, restricciones, profesiones, documentos y cupos. Si ya se completaron, pasa a espera.
- Los contactos no finalizados por rechazo o cancelación comienzan una nueva ronda pendiente de contacto. Las respuestas y confirmaciones de envío anteriores quedan en el historial y no autorizan el nuevo cupo. Abrir WhatsApp sigue sin equivaler a enviar un mensaje.
- La operación de ubicación independiente aplica la misma reconfirmación cuando la convocatoria ya está abierta. Un cambio sin diferencias se rechaza para evitar reinvitar por accidente.
- No se permiten modificaciones logísticas después del inicio ni sobre convocatorias finalizadas o canceladas.

Los avisos internos, cambios, revisiones y auditoría se guardan en la misma transacción. Las escrituras de participación y contacto comparten el bloqueo de la actividad, evitando que una aceptación simultánea conserve condiciones antiguas. Las actualizaciones y avisos se agrupan para no generar una escritura remota por cada destinatario.

## Matching por profesión

`EventPosition.required_professions` es una relación con el catálogo activo. La elegibilidad central se utiliza para recomendaciones, invitaciones y confirmaciones, incluidas las confirmaciones manuales por WhatsApp. El recorrido optimizado de PostgreSQL incorpora profesiones y documentos en su consulta de matching; no se agrega una consulta por candidato.

La coincidencia de profesión es un requisito excluyente, no un peso del ranking. Los pesos existentes de habilidades deseables, experiencia y distancia se mantienen. El catálogo exige respaldos de título para carreras profesionales y técnicas; la revisión humana debe comprobar que el documento corresponde a la profesión declarada. El sistema no interpreta diplomas ni acredita una profesión automáticamente por el nombre del archivo. **Otro oficio** es una declaración general y no sustituye una carrera específica.

## API y compatibilidad

- `PUT /api/activities/operations/events/{uuid}/logistics/`: mismo cuerpo completo de edición del evento, más `revision`, `reason` y los `id` de todas las funciones existentes. Funciones nuevas omiten `id`. No acepta cambiar estado, propietario ni responsables.
- Cada posición admite `required_professions: [ID, ...]`, con lista vacía como valor compatible por defecto. Se rechazan identificadores duplicados, inexistentes o desactivados.
- Opciones de operaciones incluye `professions`; los detalles y oportunidades públicas incluyen las profesiones requeridas y sus documentos heredados, sin revelar datos privados de candidatos.
- Participaciones incluyen `requires_reconfirmation`; durante la reinvitación incluyen `current_requirements`. Las revisiones anteriores no pueden confirmar ni aceptar las nuevas condiciones.
- `PUT /events/{uuid}/` continúa reservado a borradores y `PATCH` a correcciones informativas.

La migración es aditiva: no modifica las profesiones declaradas, usuarios, documentos ni participaciones existentes. Las convocatorias anteriores quedan sin profesiones obligatorias hasta que coordinación configure sus requisitos. No se deducen carreras desde títulos de actividades.

## Verificación y siguiente etapa

Las pruebas cubren conservación de identidad, rechazo de revisiones antiguas, nueva aceptación, reducción de cupos y espera, requisitos nuevos, disponibilidad al reprogramar, respaldos, permisos, duplicados, ubicación independiente, títulos vencidos y equivalencia del matching PostgreSQL/portable. Una prueba de concurrencia enfrenta aceptación y edición. Las pruebas de componentes comprueban el formulario, las profesiones enviadas y la cancelación de la confirmación.

El acta final incorpora las capturas del ensayo de escritura en navegador aislado, el manual de usuarios 1.2, el respaldo restaurado y la publicación b6d8369. La versión instalada se comprobó por manifiesto y servicios; no se dedujo de resultados locales.
