# Estado de entrega PRO-12

Revisión del 6 de diciembre de 2026. Este documento distingue los archivos vigentes, la evidencia histórica y las tareas de operación aún abiertas. No contiene accesos ni secretos.

La [matriz de requisitos y duplicación](REVISION_REQUISITOS_PRO12.md) contrasta el alcance con el código: distingue implementación, pruebas y operación. La [edición logística con reconfirmación y las profesiones obligatorias](EDICION_CONVOCATORIAS.md) quedaron comprobadas en el [ensayo integral](ENSAYO_INTEGRAL_FINAL.md) y publicadas en la versión `b6d83691ee52`, con la migración `activities.0012` aplicada. El circuito de escritura se ensayó en navegador sobre PostgreSQL aislado; en producción se comprobaron acceso, editor y matching sin alterar convocatorias.

La versión publicada vigente es **f48ec7ae80df**, con [CI 47673420727 aprobado](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47673420727): 436 pruebas backend y 95 frontend. La [actualización comprobada del 06-12-2026](ACTUALIZACION_PUBLICADA_2026-12-06.md) reúne avisos centrados, habilidades por categorías, cierre de convocatorias y nueva paginación. Las [capturas actuales](evidencias/publicacion-2026-12-06-f48ec7a/capturas.json) no modificaron registros de negocio. Los ensayos y respaldos anteriores conservan sus fechas y alcance.

## Documentación que se entrega

| Entregable vigente | Contenido |
|---|---|
| [Manual de usuarios, PDF](entrega/Manual_usuarios_PRO12.pdf) | Edición 1.4, 23 páginas; voluntario, solicitante, secretaría y administrador |
| [Manual de despliegue, PDF](entrega/Manual_despliegue_PRO12.pdf) y [Word editable](entrega/Manual_despliegue_PRO12.docx) | Edición 1.3, 22 páginas; Debian del curso, Supabase, instalación, actualización, respaldo y recuperación |
| [Informe de ensayo](entrega/Informe_ensayo_final_PRO12.pdf) y [acta final](ENSAYO_INTEGRAL_FINAL.md) | Resultados publicados, cobertura y límites del ensayo, sin presentar acciones simuladas como envíos reales |
| [Paquete de entrega documental](entrega/Evidencias_entrega_PRO12.zip) | Manuales actuales, informe, acta, capturas originales y manifiesto de integridad |
| [Configuración](CONFIGURACION.md), [arquitectura](ARQUITECTURA_BD.md) y [plantilla de producción](../.env.example) | Configuración vigente sin valores privados |
| [Validación de seguridad](VALIDACION_SEGURIDAD_PRO12.md) | Pruebas, evidencias y limitaciones; no equivale a certificación |

Las fuentes editables de los manuales son [usuarios](MANUAL_USUARIOS.md) y [despliegue](DESPLIEGUE_PRO12.md). Solo se conserva una edición vigente de cada archivo en entrega. Las versiones anteriores pueden recuperarse desde Git, sin mezclarlas con la documentación actual.

## Limpieza de la versión de entrega

Se retiraron configuraciones, reescrituras y pruebas del destino de funciones que ya no se utiliza. El backend admite únicamente `DEPLOYMENT_TARGET=server`; se conserva el pool acotado, los permisos y el bloqueo de cargas sin ClamAV. Solo queda la plantilla Nginx del proxy institucional. Se actualizaron referencias de arquitectura, almacenamiento, correo y originales no disponibles.

El inventario de duplicados exactos conserva el logo servido por Django y por Vite: son recursos necesarios de dos servidores de archivos distintos. Locks, migraciones y plantillas que usa autenticación no se consideran basura. No se borran la base, documentos originales, secretos activos, claves de recuperación ni respaldos cifrados privados.

Las capturas y resultados del ensayo conservan sus bytes y fechas. Los conteos de ese ensayo corresponden a su commit, no a la nueva limpieza. El manifiesto del ZIP identifica su contenido actual y los hashes permiten detectar cambios.

La [validación local de esta limpieza](evidencias/validacion-entrega-2026-12-04/resumen.json) registra 392 pruebas backend con nueve omisiones específicas de PostgreSQL, 79 frontend aprobadas y compilación correcta. Después, el [CI 47464906743 de 7d72f44](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47464906743) aprobó las 392 backend en PostgreSQL sin omisiones, 79 frontend, auditorías y artefacto. [Resultado archivado](evidencias/validacion-entrega-2026-12-04/ci-resultados.json). La publicación real se identifica por separado.

## Acta y recepción

El [acta de entrega](ACTA_ENTREGA_PRO12.md), su [Word editable](entrega/Acta_entrega_PRO12.docx) y su [PDF](entrega/Acta_entrega_PRO12.pdf) distinguen las verificaciones técnicas de las decisiones institucionales P01–P08. Es un borrador sin firmas: no acredita aceptación ni traspaso de credenciales.

## Qué queda antes de la recepción formal

1. **Publicación comprobada:** `f48ec7ae80df`, CI aprobado y 481 archivos verificados en su publicación, sin nuevas migraciones. Las evidencias actuales están enlazadas arriba. Los 429 archivos y la evidencia 09 del acta final corresponden al ensayo histórico de `b6d83691ee52`.
2. **Respaldo histórico verificado:** la copia documentada del 05-12-2026 restauró 51 tablas y tres archivos, sin ausencias inesperadas y con dos originales históricos declarados no disponibles. No es una copia posterior a f48ec7a. La custodia externa se registra aparte; nunca debe incluir la clave de recuperación en el mismo destino.
3. **Custodia y accesos:** entregar credenciales de forma privada y confirmar la copia externa separada de recovery.key, responsables y suplentes.
4. **Operación institucional:** acordar frecuencia de copias, revisión de conservación, recuperación aceptable, continuidad del hosting académico y separación de desarrollo y datos reales.
5. **Demostración:** usar una convocatoria futura y cuentas ficticias autorizadas. No confirmar un envío WhatsApp si no se envió realmente.

No faltan servicios de pago para estos procedimientos. Los plazos institucionales y la custodia son decisiones del responsable; no se inventan ni se dan por acreditados desde el código.
