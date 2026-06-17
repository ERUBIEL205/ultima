# usuarios/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('', views.login_view, name='login'),
    path('login/', views.login_view, name='login'),
    path('registro/', views.registro, name='registro'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('logout/', views.logout_view, name='logout'),
    path('agregar-factura/', views.subir_factura, name='subir_factura'),
    path('vista-previa/<str:factura_id>/', views.vista_previa, name='vista_previa'), 
    
    # resto de las rutas igual
    path('limpiar-temp/', views.limpiar_temp, name='limpiar_temp'),
    path('buscar-partidas/', views.buscar_partidas, name='buscar_partidas'),
    path('concentrado/<int:anio>/<int:mes>/', views.ver_concentrado, name='ver_concentrado'),
    path('eliminar-factura/<int:factura_id>/', views.eliminar_factura, name='eliminar_factura'),
    
    # RUTAS PARA EXCEL 
    path('descargar-poliza-excel/<int:factura_id>/', views.descargar_poliza_excel, name='descargar_poliza_excel'),
    path('descargar-informe-excel/<int:anio>/<int:mes>/', views.descargar_informe_egresos_excel, name='descargar_informe_excel'),
    
    #NUEVA RUTA PARA OBTENER TODAS LAS PARTIDAS
    path('api/partidas/todas/', views.listar_todas_partidas, name='listar_todas_partidas'),
    
    #RUTAS PARA ADMINISTRAR CAPÍTULOS
    path('catalogos/capitulos/', views.listar_capitulos, name='listar_capitulos'),
    path('catalogos/capitulos/nuevo/', views.crear_capitulo, name='crear_capitulo'),
    path('catalogos/capitulos/<int:capitulo_id>/editar/', views.editar_capitulo, name='editar_capitulo'),
    path('catalogos/capitulos/<int:capitulo_id>/eliminar/', views.eliminar_capitulo, name='eliminar_capitulo'),
    
    #RUTAS PARA ADMINISTRAR PARTIDAS
    path('catalogos/partidas/', views.listar_partidas, name='listar_partidas'),
    path('catalogos/partidas/nuevo/', views.crear_partida, name='crear_partida'),
    path('catalogos/partidas/<int:partida_id>/editar/', views.editar_partida, name='editar_partida'),
    path('catalogos/partidas/<int:partida_id>/eliminar/', views.eliminar_partida, name='eliminar_partida'),
    
    #Relacionar
    path('api/capitulos/buscar/', views.buscar_capitulos, name='buscar_capitulos'),
    path('api/capitulos/todos/', views.listar_todos_capitulos, name='listar_todos_capitulos'),
    
    #ruta para cambiar logos
    path('configurar-logo/', views.configurar_logo, name='configurar_logo'),
    path('restaurar-logo/', views.restaurar_logo_original, name='restaurar_logo'),
    path('api/previsualizar-logo/', views.previsualizar_logo, name='previsualizar_logo'),
    
    #ingreso o presupesto
    path('api/guardar-presupuesto/', views.guardar_presupuesto, name='guardar_presupuesto'),
    path('api/obtener-presupuesto/<int:anio>/<int:mes>/', views.obtener_presupuesto, name='obtener_presupuesto'),

    #validar ingreso
    path('api/validar-presupuesto/<int:anio>/<int:mes>/', views.validar_presupuesto, name='validar_presupuesto'),
    
]