# Validación y límites de seguridad

Esta guía resume el estado comprobado. Los informes de auditoría y cierre conservan sus cifras históricas; no son instrucciones de configuración.

## Estado comprobado al 5 de diciembre de 2026

La versión funcional publicada es `b6d83691ee52`, con [CI 47468114331 aprobado](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47468114331): 404 pruebas backend en PostgreSQL y 81 frontend. El [ensayo integral](ENSAYO_INTEGRAL_FINAL.md) conserva las capturas y el alcance real de las comprobaciones. La [recepción formal](ACTA_ENTREGA_PRO12.md) sigue pendiente de responsables y firmas.

## Limpieza histórica de entrega del 4 de diciembre

La revisión local pasó 392 pruebas backend con SQLite, con nueve omisiones que requieren PostgreSQL, y 79 pruebas frontend sin fallos ni omisiones. Vite compiló correctamente. Se retiraron dos pruebas frontend de la configuración de hosting eliminada; no son fallos ni funcionalidades retiradas. Las pruebas backend conservan cobertura de pool acotado, destino admitido y bloqueo documental sin antivirus. [Resumen y salidas](evidencias/validacion-entrega-2026-12-04/resumen.json).

El [CI completo 47464906743](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47464906743) aprobó el código de limpieza `7d72f44`: 392 pruebas backend en PostgreSQL sin omisiones, 79 frontend, compilación, auditorías, comprobaciones de servidor y paquete. El [resultado guardado](evidencias/validacion-entrega-2026-12-04/ci-resultados.json) identifica commit y trabajos. No acredita que el servidor ya ejecute esa versión.

## Comprobaciones reproducibles

| Comprobación | Último resultado registrado |
|---|---|
| Backend, PostgreSQL aislado de CI | 404 pruebas aprobadas sin omisiones en `b6d8369`; incluye permisos, matching, concurrencia e incidencias de originales. |
| Frontend Node | 81 pruebas aprobadas en CI 47468114331. |
| Compilación y despliegue | Vite, validación de despliegue y paquete de entrega aprobados. |
| Dependencias | CI no encontró vulnerabilidades conocidas en npm ni pip-audit. No acredita ausencia de fallos nuevos. |
| Servidor real | Debian, Nginx y Gunicorn instalados. Preflight con servicios: sin errores; avisos W005/W021 por HSTS de subdominios y preload, no habilitados sobre el dominio institucional. |
| Servicios | PostgreSQL con `verify-full` y CA de Supabase; Storage privado; ClamAV y SMTP comprobados. El usuario recibió recuperación y cambió su contraseña. |
| Recuperación externa | Respaldo cifrado final 20261205T025910Z-05ffdc0d: restauración aislada de 51 tablas y 3 archivos; 0 ausencias inesperadas y 2 originales declarados no disponibles, con historial conservado. Copia de Drive descargada y hash comprobado. |
| Navegador público | Acceso, registro, portada y solicitud revisados a 390 px sin desbordamiento horizontal. No representa todos los dispositivos. |

La evidencia anterior del servidor está asociada al [ensayo histórico de 555bd4f](https://github.com/Acastillo1637/fundacion-apoyo-comunitario/actions/runs/47456948747), que aprobó 392 pruebas backend y 81 frontend en esa fecha. No se reescriben sus conteos para hacerlos coincidir con la limpieza posterior. Las cifras de las secciones fechadas siguientes son históricas.

Para repetir:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/check-backend.ps1
npm --prefix frontend test
npm --prefix frontend run build
.venv\Scripts\python.exe scripts/check-docs.py
```

El script backend usa SQLite: omite pruebas que requieren PostgreSQL. La suite completa debe ejecutarse con las variables de una base PostgreSQL **local o CI desechable**, nunca con `.env.shared`. CI instala los locks, ejecuta pruebas y auditorías, comprueba Gunicorn y Nginx y valida enlaces documentales. No se publican credenciales ni resultados ficticios.

## Cobertura y controles

- Registro/login sin confirmación obligatoria de correo, contraseñas validadas, límites de intentos, CSRF y sesiones revocables. Recuperación al buzón principal mediante enlace firmado y caducable; ver [riesgos aceptados de no verificar al registrar](REGISTRO_SIN_VERIFICACION.md).
- MFA exigido en el portal cuando está enrolado y comprobación actual de contraseña/factor en operaciones sensibles. Django Admin mantiene sus controles adicionales. No se impone enrolamiento a todo el personal desde React.
- Permisos por rol y objeto en backend; pruebas contra propietarios/IDs manipulados, autorrevisión y cambios indebidos de privilegios. Ocultar botones no se considera control suficiente.
- Confirmaciones, cupos y cambios con transacciones, bloqueos, revisiones y restricciones; pruebas concurrentes reales sobre PostgreSQL. El ranking no reserva cupos.
- Matching: documentos aprobados vigentes para la fecha, disponibilidad completa, excepciones y cruces; orden global previo a paginar, pesos administrables y distancias Haversine. No hay IA generativa, rutas ni tiempos inventados.
- Archivos: límites de tipo, tamaño y cuota, parser en proceso separado, versiones privadas y descarga autorizada. Antimalware de producción requiere ClamAV real; los tests usan dobles controlados.
- Geocodificación domiciliaria con consentimiento y Geoapify en el backend, referencia redondeada y domicilio completo no persistido. Nominatim público permanece separado y no admite domicilios.
- WhatsApp: enlaces oficiales y seguimiento manual; intento, envío confirmado manualmente y respuesta son eventos distintos. Pruebas sin enviar mensajes reales.
- SQL mediante ORM o parámetros; React escapa textos y Leaflet usa `textContent`. No se realizó pentest externo completo ni certificación OWASP.
- Despliegue: DEBUG desactivado, HTTPS/cookies seguras, TLS PostgreSQL, entorno privado y chequeos de correo/directorios/antivirus. La configuración real está instalada en el servidor del curso; los secretos permanecen fuera de Git.

El flujo integral de `test_pro12_flow.py` es una prueba de API, no una automatización completa de navegador: registro, perfil, documentos/revisión, actividad, matching, datos de mapa, WhatsApp, aceptación manual, confirmación, cancelación y reemplazo con trazabilidad. Las pruebas de geocodificación usan datos ficticios; la conexión real de Geoapify se comprobó con un lugar público, sin domicilios privados.

## Límites reales

El sitio está publicado en https://apoyo-comunitario.alumnos.itlopez.com. La publicación de commits y las copias externas son procedimientos manuales: subir a GitHub no actualiza automáticamente el servidor. Las copias incluyen base y objetos privados; compartir solo PostgreSQL no replica archivos. La clave de recuperación debe conservarse separada del respaldo y fuera de Drive.

La bandeja de privacidad notifica a todos los administradores activos. La exportación de la base de voluntarios se limita a administración con reautenticación; no existe descarga de datos en el portal del voluntario ni exportación alternativa desde el directorio de coordinación. La conservación provisional aprobada se configura en `config/retention-policy.json` y se publica en el aviso. No ejecuta borrados automáticos: administración debe evaluar retenciones, atender solicitudes y registrar sus actuaciones. La edición logística de convocatorias futuras abiertas conserva funciones e historial, libera cupos y exige reconfirmación mediante transacciones y control de revisión. Las profesiones obligatorias y sus respaldos documentales influyen en la elegibilidad. Véase [edición de convocatorias](EDICION_CONVOCATORIAS.md).

Las revisiones visuales cubren escenarios concretos de escritorio y móvil, no todos los dispositivos ni conformidad WCAG. Una auditoría de dependencias sin avisos no prueba invulnerabilidad ni cumplimiento normativo.

## Referencias normativas de la evaluación histórica

La [Ley 19.628](https://www.bcn.cl/leychile/Navegar?dt=open&idLey=19628) es referencia para el tratamiento de datos personales. La [Ley 21.719](https://www.bcn.cl/balance-legislativo/detalle/ficha_LEY_21719_2024-12-13) introduce el nuevo marco con entrada en vigor el 1 de diciembre de 2026: esta referencia histórica no sustituye una revisión institucional de la normativa vigente al recibir el sistema. La conservación provisional y el canal administrativo están definidos; siguen siendo necesarias la evaluación institucional del tratamiento y su revisión jurídica. No se declara cumplimiento legal.

La Ley 21.459 se considera respecto de accesos no autorizados e integridad: los controles técnicos ayudan a prevenir abusos, pero no certifican cumplimiento. La [Ley 21.663](https://www.bcn.cl/leychile/Navegar?idNorma=1202434&idParte=10496176&idVersion=2025-01-01) vincula su aplicación a servicios esenciales y operadores calificados. Tener una web de voluntariado no basta para afirmar que esta fundación está sujeta a todas sus obligaciones; faltan antecedentes de actividades y calificación. Esta es una evaluación técnica preliminar, no un dictamen jurídico.

OWASP Top 10 y API Security Top 10 orientan la revisión de permisos, validación, archivos y exposición de datos; no se obtuvo una certificación OWASP ni se afirma invulnerabilidad.

Actualización del registro y coordinación: pasaron 109 pruebas enfocadas de backend y comprobaciones finales de normalización chilena, consentimiento, creación de cuenta e invitaciones. No requiere migraciones ni modifica las autorizaciones existentes.

## Revisión de navegación, seguridad y duplicación — 27 de noviembre de 2026

Se revisaron los controles de React, las rutas y los permisos de backend. El inventario estático final identifica 223 elementos `button`, `a` y `form`. Las nueve alertas iniciales sobre botones de Seguridad de cuenta eran falsos positivos: sus formularios se construyen mediante una función auxiliar con envío real. No se encontraron referencias indefinidas ni importaciones sin uso en los módulos de aplicación después de las correcciones.

En navegador se recorrieron 34 destinos de navegación lateral entre voluntario, secretaría, administración y solicitante, además de acceso, ayuda, seguridad y portada. Se usó PostgreSQL local aislado y cuentas sintéticas; no se modificaron Supabase, credenciales reales ni consentimientos. Se comprobó abrir/cancelar la edición publicada, navegar al matching, recargar conservando la convocatoria y cambiar de evento retirándolo de la URL. Esta cobertura no equivale a pulsar cada posible acción destructiva ni a un pentest externo.

Correcciones realizadas:

- La edición informativa publicada contenía controles de mapa con un setter inexistente. Los controles de ubicación/remoto pertenecen ahora al editor de borradores; la actualización publicada conserva su lista de campos autorizados.
- Las respuestas detalladas de eventos incluyen inicio y término con zona horaria. El frontend puede impedir finalizar antes del término y controlar correctamente la edición de ubicación; el backend sigue validando esas restricciones.
- La reinvitación de un respaldo usa su función original, aunque otra función sea la primera del evento.
- El evento seleccionado se mantiene en la ruta del matching/participantes y sobrevive a recargar. Nuestra comunidad lleva al apartado correspondiente de la portada.
- Se retiró la exportación local del directorio de coordinación. Solo se mantiene la exportación administrativa protegida del backend.
- Todas las respuestas `/api/`, incluidos errores, llevan `Cache-Control: private, no-store, no-cache, must-revalidate, max-age=0` y `Vary: Cookie`. Los recursos estáticos mantienen su caché. Esta política de navegador/proxy no elimina las optimizaciones internas de consultas y caché autorizada.
- El acceso nativo antiguo `/accounts/login/` redirige al portal y rechaza POST con 405. Se evita un segundo formulario de acceso; recuperación y controles de autenticación permanecen cubiertos por pruebas.
- Se eliminó el componente antiguo `VolunteerDirectory` sin referencias y las importaciones sobrantes. Las copias del logo para Django/Vite y las plantillas base de entrada/MFA se conservan porque son recursos de cada sistema. No se detectaron cuerpos idénticos de funciones Python de cuatro o más instrucciones.

Resultados finales: 356 pruebas de backend aprobadas sobre PostgreSQL 17 aislado y 75 pruebas frontend aprobadas, sin omisiones. Incluyen las nuevas regresiones de edición publicada/borradores, función del respaldo, selección del evento, ancla de portada, cabeceras privadas y ruta antigua de acceso. La compilación Vite terminó correctamente y los 21 documentos Markdown no tienen enlaces locales rotos.

Auditoría de dependencias: `npm audit --json` no encontró vulnerabilidades conocidas; `pip-audit` tampoco en las 18 dependencias Python del lock base ni en las 19 del conjunto de producción, incluido Gunicorn. Son resultados del catálogo consultado, no una garantía de ausencia de vulnerabilidades nuevas.

`check` y `makemigrations --check --dry-run` pasaron sin cambios de esquema. `check --deploy` se ejecutó con configuración ficticia de producción, sin conectar servicios: no produjo errores y mostró W005/W021 por HSTS de subdominios y preload. Estas opciones se mantienen desactivadas hasta definir dominio, subdominios y HTTPS del hosting; no se activan automáticamente sobre dominios desconocidos. En esa revisión histórica no se verificaron SMTP, antivirus, TLS ni almacenamiento reales; el preflight posterior del 5 de diciembre sí comprobó estos servicios. Véase el ensayo integral final.

Referencias técnicas: [lista de despliegue de Django](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/), [OWASP API Security Top 10](https://owasp.org/API-Security/editions/2023/en/0x11-t10/) y [guía de seguridad Django de OWASP](https://cheatsheetseries.owasp.org/cheatsheets/Django_Security_Cheat_Sheet.html).

## Lista de comprobación para la entrega

- Repetir las pruebas y publicar el paquete aprobado por CI; verificar salud, acceso y recursos estáticos después del cambio.
- Demostrar con las cuentas ficticias conservadas: perfil, disponibilidad, documentos, matching y mapa; apertura de WhatsApp, confirmación manual de envío, respuesta, cupo e historial. Abrir WhatsApp no acredita envío ni aceptación.
- Conservar el respaldo cifrado externo y su clave por separado. Dos originales históricos están declarados no disponibles: no se recrean ni se presentan como documentos recuperados.
- Repetir respaldos tras cambios relevantes y aplicar manualmente la política de conservación. No hay automatización de Drive, despliegue ni eliminación.
- Los proveedores de correo, geocodificación y mapas tienen disponibilidad y límites propios. Las pruebas no constituyen pentest externo, certificación de accesibilidad ni dictamen legal.

La integración de Almendra incorpora la finalización automática de convocatorias abiertas cuyo término ya pasó. Se ejecuta al consultar el listado autorizado de actividades, no mediante una tarea programada. Registra transición y auditoría como sistema, incrementa revisión y no duplica trazas al repetir la consulta. No modifica borradores, canceladas ni actividades futuras. La migración `activities.0011` permite autor nulo para esta actuación automática.

Ensayo final del 4 de diciembre: recorridos publicados de los cuatro perfiles, mapas con y sin filtro, controles HTTP y revisión móvil; evidencia y límites en [el acta de cierre](CIERRE_WEB.md). Se corrigió la identificación de actores automáticos sin alterar su historial.
