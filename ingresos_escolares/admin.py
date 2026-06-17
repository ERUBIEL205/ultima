from django.contrib import admin
from .models import (
    Alumno,
    ConceptoPago,
    RecursoFinanciero,
    Recibo,
    BalanceMensual
)


@admin.register(Alumno)
class AlumnoAdmin(admin.ModelAdmin):
    list_display = (
        'matricula',
        'apellido_paterno',
        'apellido_materno',
        'nombres',
        'grado',
        'grupo'
    )

    search_fields = (
        'matricula',
        'nombres',
        'apellido_paterno',
        'apellido_materno'
    )


@admin.register(ConceptoPago)
class ConceptoPagoAdmin(admin.ModelAdmin):
    list_display = (
        'clave',
        'concepto',
        'cuota',
        'grupo',
        'subgrupo'
    )

    search_fields = (
        'clave',
        'concepto'
    )


@admin.register(RecursoFinanciero)
class RecursoFinancieroAdmin(admin.ModelAdmin):
    list_display = (
        'nombre',
        'activo'
    )


@admin.register(Recibo)
class ReciboAdmin(admin.ModelAdmin):
    list_display = (
        'folio',
        'alumno',
        'concepto',
        'importe',
        'estatus',
        'fecha'
    )

    search_fields = (
        'folio',
    )


@admin.register(BalanceMensual)
class BalanceMensualAdmin(admin.ModelAdmin):
    list_display = (
        'mes',
        'anio',
        'ingresos',
        'total_disponible'
    )