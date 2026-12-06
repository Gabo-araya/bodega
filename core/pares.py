"""Pares simétricos con nota: componentes equivalentes (CAT-8, D-044) y proyectos relacionados
(PRY-9, D-045).

Cada par se guarda una vez, con el menor `pk` primero (una restricción del modelo lo exige),
vale en ambos sentidos y no forma cadenas: A-B y B-C no hacen A-C. Se marcan y se quitan en
una página propia del objeto (`editar` y `quitar`, con la plantilla core/pares.html).
"""

from dataclasses import dataclass

from django import forms
from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render

from core.formularios import EstiloBootstrap


@dataclass
class Par:
    """Visto desde un objeto: el otro, la nota y el pk del par (para quitarlo)."""

    otro: object
    nota: str
    pk: int


class Pares:
    """Las consultas de un modelo de pares con dos claves foráneas y una `nota`."""

    def __init__(self, modelo, campo_a, campo_b):
        self.modelo, self.a, self.b = modelo, campo_a, campo_b

    def _de(self, pk):
        return Q(**{self.a: pk}) | Q(**{self.b: pk})

    def de(self, objeto, consulta):
        """Los pares de `objeto`, con cada otro traído de `consulta` (y en su orden)."""
        filas = list(
            self.modelo.objects.filter(self._de(objeto.pk)).values_list(
                'pk', self.a, self.b, 'nota'
            )
        )
        if not filas:  # Lo común: sin una consulta más
            return []
        otros = {b if a == objeto.pk else a: (pk, nota) for pk, a, b, nota in filas}
        return [Par(o, otros[o.pk][1], otros[o.pk][0]) for o in consulta.filter(pk__in=otros)]

    def marcar(self, uno, otro, nota=''):
        """El que llama revisa antes que no sean el mismo ni ya estén marcados."""
        a, b = sorted((uno.pk, otro.pk))
        return self.modelo.objects.create(**{f'{self.a}_id': a, f'{self.b}_id': b, 'nota': nota})

    def quitar(self, objeto, par_pk):
        """Quita el par si es de `objeto`; devuelve si había algo que quitar."""
        borrados, _ = self.modelo.objects.filter(self._de(objeto.pk), pk=par_pk).delete()
        return bool(borrados)

    def mapa(self, pks):
        """{pk: {pks de sus pares}} de los `pks` que tienen alguno, en una sola consulta."""
        pks = set(pks)
        if not pks:
            return {}
        filas = self.modelo.objects.filter(
            Q(**{f'{self.a}__in': pks}) | Q(**{f'{self.b}__in': pks})
        ).values_list(self.a, self.b)
        resultado = {}
        for a, b in filas:
            if a in pks:
                resultado.setdefault(a, set()).add(b)
            if b in pks:
                resultado.setdefault(b, set()).add(a)
        return resultado


class FormularioPar(EstiloBootstrap, forms.Form):
    otro = forms.ModelChoiceField(queryset=None)
    nota = forms.CharField(label='Nota', max_length=120, required=False)

    def __init__(self, *args, opciones, textos, **kwargs):
        super().__init__(*args, **kwargs)
        campo = self.fields['otro']
        campo.queryset = opciones
        campo.label = textos['etiqueta']
        campo.empty_label = textos['elegir']
        self.fields['nota'].help_text = textos['ayuda_nota']


def editar(request, objeto, pares, *, consulta, opciones, textos, plantilla_item, url_quitar):
    """La página de los pares de `objeto`: los marcados, para quitarlos, y uno nuevo.

    `consulta`: de dónde se traen los otros para mostrarlos; `opciones`: entre cuáles se elige
    uno nuevo (sin el mismo ni los ya marcados); `textos`: lo que dice la página.
    """
    actuales = pares.de(objeto, consulta)
    ya = [objeto.pk, *(p.otro.pk for p in actuales)]
    formulario = FormularioPar(
        request.POST or None, opciones=opciones.exclude(pk__in=ya), textos=textos
    )
    if request.method == 'POST' and formulario.is_valid():
        otro = formulario.cleaned_data['otro']
        pares.marcar(objeto, otro, formulario.cleaned_data['nota'])
        messages.success(request, textos['marcado'].format(uno=objeto, otro=otro))
        return redirect(request.path)
    contexto = {
        'objeto': objeto,
        'pares': actuales,
        'formulario': formulario,
        'textos': textos,
        'plantilla_item': plantilla_item,
        'url_quitar': url_quitar,
        'migas': objeto.migas(),
    }
    return render(request, 'core/pares.html', contexto)


def quitar(request, objeto, pares, par_pk, volver):
    """Quita un par de `objeto` (POST); uno de otro objeto no existe."""
    if not pares.quitar(objeto, par_pk):
        raise Http404
    messages.success(request, 'Se quitó.')
    return redirect(volver)
