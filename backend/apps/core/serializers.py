"""Campos compartidos por los serializers de parámetros de consulta.

DRF trata un ``QueryDict`` como formulario HTML y, para los ``BooleanField``
ausentes, devuelve ``default_empty_html`` (``False``) en lugar de omitir el
campo. Eso convertiría ``?pending=true`` en un filtro siempre presente: el
campo ``pending`` del serializer de compras llegaría como ``False`` aunque el
cliente no lo envíe. ``QueryBooleanField`` desactiva ese comportamiento para
que un parámetro ausente se omita y ``None`` signifique «sin filtro».
"""

from __future__ import annotations

from rest_framework import serializers
from rest_framework.fields import empty


class QueryBooleanField(serializers.BooleanField):
    """Booleano de consulta que distingue «ausente» de «falso»."""

    default_empty_html = empty
