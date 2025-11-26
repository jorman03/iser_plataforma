from django.urls import path
from . import views

urlpatterns = [
    # Vista Principal de Registro (Ruta para Docentes)
    path('registro/', views.registro_asistencia_view, name='registro_asistencia'),
    
    # --- Vistas de Reportes de Administrador ---
    path('reporte/admin/', views.reporte_admin_view, name='reporte_admin'),
    path('reporte/pdf/', views.reporte_pdf_view, name='reporte_pdf'),
    
    # --- Vista AJAX ÚNICA que queda para el formulario en cascada ---
    # Asumo que esta es la única función AJAX que necesitas ahora.
    path('ajax/load-asignaturas/', views.ajax_load_asignaturas, name='ajax_load_asignaturas'),
    
    # LAS SIGUIENTES RUTAS FUERON ELIMINADAS PARA RESOLVER EL AttributeError:
    # path('ajax/load-grupos/', views.ajax_load_grupos, name='ajax_load_grupos'),
    # path('ajax/get-horario-detalle/', views.ajax_get_horario_detalle, name='ajax_get_horario_detalle'),
]