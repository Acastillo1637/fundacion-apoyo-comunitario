# Acta de entrega — PRO-12

BORRADOR PARA REVISIÓN · Recepción y firmas pendientes

## 1. Identificación y alcance

**Proyecto:** Sistema de Gestión de Voluntariados para Fundación Apoyo Comunitario (PRO-12).

**Preparado:** 5 de diciembre de 2026. Esta fecha corresponde a la elaboración del acta, no a una recepción firmada.

**Fecha efectiva y lugar de entrega:** [PENDIENTE DE DEFINIR].

**Equipo que entrega:** Amaro Castillo y Almendra [PENDIENTE: confirmar nombres completos].

**Representante receptor, cargo y entidad:** [PENDIENTE DE DEFINIR].

**Sitio:** https://apoyo-comunitario.alumnos.itlopez.com

**Repositorio:** https://github.com/Acastillo1637/fundacion-apoyo-comunitario

**Versión funcional publicada:** b6d83691ee52d684154fee7b84c080ba84c575e2. Los cambios documentales posteriores no suponen un nuevo despliegue del programa.

Se presenta para recepción una plataforma React/Vite y Django con PostgreSQL y almacenamiento privado en Supabase, publicada en Debian del curso mediante Nginx y Gunicorn. Incluye perfiles y roles, solicitudes, convocatorias, matching, mapas, documentos, disponibilidad, participación, reconfirmación, reemplazos y trazabilidad. WhatsApp funciona mediante enlaces y envío manual.

Esta acta registra resultados y pendientes. No constituye aceptación firmada, certificación de seguridad ni compromiso de disponibilidad de proveedores.

## 2. Entregables y comprobaciones

- Manual de usuarios 1.2: PDF, 19 páginas, con funciones por perfil.
- Manual de despliegue y operación 1.2: Word y PDF, 22 páginas; instalación, actualización, respaldo y recuperación.
- Informe de ensayo final: PDF, seis páginas; fuente ENSAYO_INTEGRAL_FINAL.md y capturas originales con manifiesto.
- Código e historial en el repositorio; plantilla .env.example sin credenciales.
- Paquete Evidencias_entrega_PRO12.zip con documentos e índices de integridad SHA-256. No contiene base operativa, secretos ni claves de recuperación.
- Esta acta en Word y PDF; fuente ACTA_ENTREGA_PRO12.md.

CI 47468114331 aprobó 404 pruebas backend sobre PostgreSQL y 81 frontend, compilación, auditorías y comprobaciones de despliegue. El ensayo en navegador utilizó una base PostgreSQL aislada: registro, requisitos, matching/mapa, apertura de WhatsApp, seguimiento manual, cupos, edición/reconfirmación, retiro y reemplazo.

En producción se verificaron acceso, editor y matching sin guardar cambios en convocatorias. Se comprobaron 429 archivos de publicación, salud HTTPS 200, servicios y migración activities.0012 aplicada, sin migraciones pendientes. Las pruebas HTTP incluyeron bloqueo de acceso no autorizado y de login sin CSRF.

Respaldo final 20261205T025910Z-05ffdc0d: restauración aislada de 51 tablas y tres archivos, cero ausencias inesperadas y dos originales históricos declarados no disponibles. La copia cifrada descargada de Drive coincidió con SHA-256 fc04de4adb8460dd58407ca344ee339f16ae9b5e780fa381305f311e4ebc14e6. La clave se conserva separada; su entrega al receptor aún debe confirmarse.

## 3. Decisiones pendientes de recepción

Todos los puntos siguientes requieren un responsable y una fecha acordados. No se asignan compromisos institucionales desde el código.

| ID | Definición pendiente | Responsable / fecha |
|---|---|---|
| P01 | Designar representante receptor, administrador operativo y suplente; confirmar nombres completos del equipo. | [PENDIENTE] / [PENDIENTE] |
| P02 | Confirmar acceso del receptor a servicios y entrega privada de secretos; designar custodio y segunda custodia de la clave de recuperación, separada de Drive. | [PENDIENTE] / [PENDIENTE] |
| P03 | Acordar frecuencia de copias externas, comprobación de integridad y ensayos de restauración. No hay automatización activada. | [PENDIENTE] / [PENDIENTE] |
| P04 | Aprobar pérdida máxima de datos admisible (RPO) y tiempo objetivo de recuperación (RTO). No se han comprometido valores. | [PENDIENTE] / [PENDIENTE] |
| P05 | Confirmar duración del hosting académico y plan de continuidad al terminar su disponibilidad. | [PENDIENTE] / [PENDIENTE] |
| P06 | Definir separación permanente de desarrollo, pruebas y datos operativos; responsables de revisión y publicación manual. | [PENDIENTE] / [PENDIENTE] |
| P07 | Asignar responsable y fecha de revisión de conservación y solicitudes de privacidad; revisar institucionalmente el tratamiento de datos. | [PENDIENTE] / [PENDIENTE] |
| P08 | Fijar fecha de demostración, convocatoria futura y contraste de los documentos con la pauta académica final. | [PENDIENTE] / [PENDIENTE] |

Los plazos provisionales de conservación ya aprobados permanecen en config/retention-policy.json: revisión tras 12 meses de inactividad, documentos 90 días desde reemplazo/vencimiento, participación dos años, contactos y auditoría un año, respaldos 90 días. Su aplicación es manual, con las excepciones y condiciones documentadas. P07 no sustituye ni reinicia esos plazos.

## 4. Custodia, accesos y límites conocidos

Lista para completar durante el traspaso; una casilla vacía no acredita que la entrega se haya realizado.

- [ ] Confirmar acceso autorizado del equipo receptor al repositorio y sus permisos.
- [ ] Entregar acceso al servidor por Guacamole y comprobar administración del servicio.
- [ ] Confirmar administración de Supabase, base PostgreSQL y bucket privado.
- [ ] Confirmar custodia del buzón Gmail, contraseña de aplicación y cuenta Geoapify mediante canal privado.
- [ ] Verificar acceso al respaldo cifrado en Drive y custodia separada de la clave de recuperación.
- [ ] Confirmar administrador y suplente, registro de accesos y procedimiento para revocar al equipo saliente cuando corresponda.

No copiar contraseñas, claves API, entornos privados ni la clave de recuperación en esta acta o en el paquete documental.

Dos originales documentales históricos no están disponibles. Se conserva su historial y estado explícito; no satisfacen requisitos obligatorios. No se recrearon certificados ni se eliminó el historial para ocultar la incidencia.

La apertura de WhatsApp no prueba envío ni recepción. El envío y la respuesta se registran manualmente; no se enviaron mensajes reales durante el ensayo aislado. Los archivos ficticios del ensayo no acreditan títulos ni antecedentes reales. La geocodificación y el correo real no se repitieron como parte de ese circuito aislado.

CI y las revisiones realizadas no equivalen a pentest externo ni garantizan ausencia de vulnerabilidades. Copias, publicaciones y conservación siguen siendo manuales. La continuidad del servidor académico y los servicios externos debe confirmarse institucionalmente.

## 5. Recepción, observaciones y firmas

Completar únicamente al realizar la recepción. No hay ninguna opción seleccionada por defecto.

- [ ] Recibido con los pendientes P01–P08 y las observaciones consignadas.
- [ ] Recepción diferida hasta resolver los puntos indicados abajo.

**Observaciones, pendientes aceptados y condiciones acordadas:**

________________________________________________________________________

________________________________________________________________________

________________________________________________________________________

**Fecha efectiva de recepción y lugar:** ______________________________________

**Entrega — Amaro (nombre completo por confirmar)**

Firma: _________________________________________________________________

**Entrega — Almendra (nombre completo por confirmar)**

Firma: _________________________________________________________________

**Recepción — representante designado**

Nombre y cargo: ________________________________________________________

Firma: _________________________________________________________________

La firma, cuando exista, deberá acompañarse de las observaciones y decisiones efectivamente acordadas. Este borrador no contiene firmas ni acredita un traspaso de credenciales ya concluido.
