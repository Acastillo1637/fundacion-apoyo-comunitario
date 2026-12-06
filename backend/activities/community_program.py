"""Presentation programme, with no asserted partnerships or real service requests."""
from calendar import monthcalendar
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

PROGRAMME = [
    ('Limpieza y retiro de escombros livianos en el barrio', 'Maipú', 'Retiro de escombros livianos', 'Separación de residuos'),
    ('Alimento y mantas para perros rescatados', 'La Florida', 'Organización de alimento para animales', 'Clasificación de donaciones'),
    ('Recuperación de jardineras y espacios de encuentro', 'Renca', 'Jardinería', 'Pintura'),
    ('Kits de higiene para familias con necesidades de apoyo', 'Santiago', 'Preparación de kits', 'Distribución de ayuda'),
    ('Patios limpios y seguros para compartir', 'Puente Alto', 'Orden y limpieza de patios', 'Separación de residuos'),
    ('Paseos y bienestar para perros en acogida', 'La Florida', 'Paseo responsable de perros', 'Cuidado básico de animales'),
    ('Libros y útiles para comenzar el año escolar', 'San Bernardo', 'Preparación de materiales educativos', 'Clasificación de donaciones'),
    ('Orden de donaciones para organizaciones solidarias', 'Estación Central', 'Organización de bodegas', 'Inventario de materiales'),
    ('Recuperación de bancas y mobiliario comunitario', 'Cerrillos', 'Restauración de mobiliario', 'Pintura'),
    ('Encuentro y acompañamiento a personas mayores', 'San Miguel', 'Acompañamiento a personas mayores', 'Acogida y orientación'),
    ('Abrigo y artículos de invierno para familias', 'Lo Prado', 'Clasificación de donaciones', 'Distribución de ayuda'),
    ('Limpieza y preparación de espacios para animales', 'Peñalolén', 'Limpieza de espacios para animales', 'Cuidado básico de animales'),
    ('Canastas de alimentos para redes de apoyo barrial', 'Quinta Normal', 'Preparación de kits', 'Inventario de materiales'),
    ('Apoyo logístico a fundaciones y organizaciones de ayuda', 'Santiago', 'Apoyo logístico', 'Organización de jornadas'),
    ('Retiro de residuos y recuperación de un espacio vecinal', 'Renca', 'Retiro de escombros livianos', 'Reciclaje'),
    ('Mantas y alimento para animales durante el invierno', 'Macul', 'Organización de alimento para animales', 'Clasificación de donaciones'),
    ('Huerto y compostaje para el encuentro comunitario', 'La Granja', 'Huertos comunitarios', 'Separación de residuos'),
    ('Materiales y donaciones para familias del sector', 'Puente Alto', 'Clasificación de donaciones', 'Distribución de ayuda'),
    ('Jornada de primavera para recuperar áreas verdes', 'Maipú', 'Jardinería', 'Limpieza de espacios comunitarios'),
    ('Apoyo a una jornada de adopción responsable', 'Ñuñoa', 'Apoyo en adopción responsable', 'Acogida y orientación'),
    ('Pintura y cuidado de espacios comunitarios', 'San Joaquín', 'Pintura', 'Limpieza de espacios comunitarios'),
    ('Orientación digital para personas mayores', 'San Miguel', 'Alfabetización digital', 'Escucha activa'),
    ('Organización de insumos para otras fundaciones', 'Estación Central', 'Inventario de materiales', 'Organización de bodegas'),
    ('Recuperación de patios y cierre del ciclo comunitario', 'Cerrillos', 'Orden y limpieza de patios', 'Trabajo en equipo'),
]


def schedule(start):
    """Two future Saturdays per month, starting with the requested calendar month."""
    for index, item in enumerate(PROGRAMME):
        month_index = start.year * 12 + start.month - 1 + index // 2
        year, month = divmod(month_index, 12)
        saturdays = [date(year, month + 1, week[5]) for week in monthcalendar(year, month + 1) if week[5]]
        candidates = [day for day in saturdays if day >= start]
        if len(candidates) < 2:
            raise ValueError('El mes inicial debe conservar al menos dos sábados disponibles.')
        day = candidates[min(1 + index % 2 * 2, len(candidates) - 1)] if len(candidates) >= 4 else candidates[index % 2]
        begins = datetime.combine(day, time(9), tzinfo=ZoneInfo('America/Santiago'))
        yield index, item, begins, begins + timedelta(hours=4)
