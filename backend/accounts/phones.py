import re

from rest_framework import serializers


def chilean_mobile(value):
    raw = str(value).strip()
    # Accept the national input or the existing international storage format only.
    if not re.fullmatch(r'(?:9[0-9]{8}|\+?569[0-9]{8})', raw):
        raise serializers.ValidationError('Ingresa exactamente 9 dígitos, comenzando con 9. El código +56 se agrega automáticamente.')
    digits = raw.lstrip('+')
    if len(digits) == 9:
        digits = '56' + digits
    return '+' + digits


class ChileanMobileField(serializers.CharField):
    def __init__(self, **kwargs):
        super().__init__(max_length=12, **kwargs)

    def to_internal_value(self, value):
        return chilean_mobile(super().to_internal_value(value))
