# Programación comunitaria y catálogo de habilidades

Actualización del 6 de diciembre de 2026.

## Catálogo

Las habilidades se agrupan en comunidad y acompañamiento, apoyo en terreno, organización y logística, cuidado animal, comunicación y tecnología, y educación y primeros auxilios. La categoría se configura desde administración. El voluntario puede buscar sin tildes y mostrar solo su selección; filtrar no elimina selecciones.

El catálogo de referencia contiene 37 habilidades. Añadir una habilidad no acredita competencias ni modifica los requisitos de profesiones. Primeros auxilios y apoyo escolar conservan las reglas documentales obligatorias. Las tareas en terreno no constituyen una evaluación de salud o capacidad física: también existen funciones de organización sin carga.

## Actividades de la presentación

La carga autorizada prepara 24 convocatorias en 12 meses, con dos funciones y diez cupos por actividad. Para la entrega de diciembre de 2026 el período comienza el 06-12-2026 y termina en noviembre de 2027. No crea usuarios, participantes, asistencia, invitaciones, notificaciones ni mensajes.

Los títulos, descripciones, necesidades y observaciones de la web usan contenido de la actividad, sin etiquetas DEMO o ficticio. El origen de la carga se conserva en el registro técnico de auditoría, sin trasladarlo a los formularios de operación. No se atribuyen alianzas o compromisos a terceros. Los lugares, permisos y recursos deben confirmarse antes de ejecutar las jornadas. No se inventan certificados ni respuestas de voluntarios.

Las labores de limpieza excluyen residuos peligrosos, demolición y maquinaria; el cuidado animal excluye intervenciones veterinarias. No se programan prestaciones clínicas, trabajos eléctricos, trabajos en altura ni atención directa a menores sin los controles correspondientes.

## Carga explícita e integridad

Ejecutar con el entorno privado del servidor y la versión que incluye `volunteers.0006`. Primero consultar sin modificar datos:

```bash
python scripts/production-manage.py --env-file /etc/fundacion/backend.env prepare_community_program --start-date 2026-12-06
```

Para aplicar, indicar el identificador de una cuenta activa de administración o coordinación y reconocer el uso de presentación:

```bash
python scripts/production-manage.py --env-file /etc/fundacion/backend.env prepare_community_program --start-date 2026-12-06 --actor ID_RESPONSABLE --acknowledge-presentation --apply
```

La transacción conserva los datos existentes. Los identificadores estables evitan duplicar el lote al repetirlo con la misma fecha; no se reabren actividades canceladas ni se sobrescriben ediciones. Cambiar la fecha identifica otro lote: revisar la vista previa antes de aplicar.

Opcionalmente, `--reference-locations /ruta/privada/referencias.json` admite un objeto por comuna con `latitude`, `longitude` y `source`. Deben ser referencias comunales verificadas, nunca domicilios o sedes inventadas. Si existen, las notas internas y la descripción pública aclaran que el mapa es referencial y el encuentro sigue por confirmar. Sin referencia válida no se inventan coordenadas; el matching sigue funcionando sin puntuación de distancia calculable.

La migración añade una categoría con valor predeterminado compatible con versiones anteriores. No elimina habilidades, profesiones, declaraciones ni historia. La carga mantiene los requisitos protegidos y registra el responsable de los nuevos catálogos y convocatorias.
