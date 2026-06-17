from django.urls import path
from . import views

urlpatterns = [

    path(
        'alumnos/',
        views.alumnos,
        name='alumnos'
    ),

    path(
        'alumnos/eliminar/<int:alumno_id>/',
        views.eliminar_alumno,
        name='eliminar_alumno'
    ),
    path('conceptos-pago/', views.conceptos_pago, name='conceptos_pago'),
    path('recursos-financieros/', views.recursos_financieros, name='recursos_financieros'),
    path('recibos/', views.recibos, name='recibos'),
    path('balance-mensual/', views.balance_mensual, name='balance_mensual'),
    path(
    'conceptos-pago/',
    views.conceptos_pago,
    name='conceptos_pago'
),

    path(
        'conceptos-pago/eliminar/<int:concepto_id>/',
        views.eliminar_concepto,
        name='eliminar_concepto'
),
    path(
        'recursos-financieros/',
        views.recursos_financieros,
        name='recursos_financieros'
),

    path(
        'recursos-financieros/eliminar/<int:recurso_id>/',
        views.eliminar_recurso,
        name='eliminar_recurso'
),
    path(
        'recibos/',
        views.recibos,
        name='recibos'
),

    path(
        'recibos/eliminar/<int:recibo_id>/',
        views.eliminar_recibo,
        name='eliminar_recibo'
),
   path(
        'balance-mensual/',
        views.balance_mensual,
        name='balance_mensual'
),

    path(
        'balance-mensual/eliminar/<int:balance_id>/',
        views.eliminar_balance,
        name='eliminar_balance'
),
]