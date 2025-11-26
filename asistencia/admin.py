from django.contrib import admin
from .models import (
    Docente, 
    Administrador, 
    Programa, 
    Asignatura, # Asignatura ahora incluye los campos de horario
    RegistroAsistenciaManual
    # HorarioAsignatura ELIMINADO
)
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin

# ----------------------------------------------------------------------
# Configuraciones de Modelos
# ----------------------------------------------------------------------

# Clase base para control de permisos (solo Superuser puede eliminar/modificar la configuración)
class BaseAdmin(admin.ModelAdmin):
    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser
    
    def has_change_permission(self, request, obj=None):
        # Permitir la modificación solo al superusuario y staff (solo para usuarios del sistema)
        return request.user.is_superuser or request.user.is_staff

# ----------------------------------------------------------------------
# 1. Modelos Esenciales para el Superusuario (Configuración y Relaciones)
# ----------------------------------------------------------------------

@admin.register(Docente)
class DocenteAdmin(BaseAdmin):
    list_display = ('user', 'programa_display') 
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    list_filter = ('programas__nombre',)
    filter_horizontal = ('programas',) # Permite gestionar M2M en el admin

    def programa_display(self, obj):
        # Muestra los programas a los que pertenece el docente
        return ", ".join([p.nombre for p in obj.programas.all()])
    programa_display.short_description = 'Programas Asignados'

@admin.register(Administrador)
class AdministradorAdmin(BaseAdmin):
    list_display = ('user',)
    search_fields = ('user__username',)

@admin.register(Programa)
class ProgramaAdmin(BaseAdmin):
    list_display = ('nombre', 'codigo')
    search_fields = ('nombre', 'codigo')

# class HorarioInline(admin.TabularInline): ELIMINADO: Ya no existe el modelo HorarioAsignatura
#     model = HorarioAsignatura
#     extra = 1
#     fields = ('grupo', 'dia', 'hora_inicio', 'hora_fin', 'aula', 'docente_responsable') 

@admin.register(Asignatura)
class AsignaturaAdmin(BaseAdmin):
    # La Asignatura ahora contiene el horario, ajustamos list_display y eliminamos inlines.
    list_display = (
        'nombre', 
        'codigo', 
        'programa', 
        'semestre_curricular', 
        'grupo', 
        'dia', 
        'hora_inicio', 
        'hora_fin', 
        'aula'
    )
    search_fields = ('nombre', 'codigo', 'programa__nombre', 'grupo', 'aula')
    list_filter = ('programa', 'dia', 'semestre_curricular') 
    # inlines = [HorarioInline] ELIMINADO
    
    # docente_display ELIMINADO: El docente ya no está en el modelo Asignatura (Clase Programada)
    # def docente_display(self, obj):
    #     ...

# ----------------------------------------------------------------------
# 2. Modelos de Registro de Asistencia
# ----------------------------------------------------------------------

@admin.register(RegistroAsistenciaManual)
class RegistroAsistenciaManualAdmin(BaseAdmin):
    # Referencia a 'horario' ELIMINADA, ya que la información se obtiene directamente de 'asignatura'
    list_display = (
        'asignatura_info', 
        'docente', 
        'fecha', 
        'clase_dictada', 
        'hora_inicio', 
        'hora_fin', 
        'duracion_minutos', 
        'observaciones'
    )
    
    # Filtros actualizados
    list_filter = ('fecha', 'docente__programas__nombre', 'asignatura__nombre', 'clase_dictada') 
    search_fields = ('docente__user__username', 'asignatura__nombre', 'observaciones')
    
    # Definición explícita de los campos para el formulario (eliminando 'horario')
    fieldsets = (
        (None, {
            'fields': (
                'asignatura', 
                'docente', 
                'fecha', 
                'clase_dictada',
                'hora_inicio', 
                'hora_fin', 
                'duracion_minutos', 
                'observaciones'
            )
        }),
    )

    # Añadir una columna que muestra el detalle de la clase (día, hora)
    def asignatura_info(self, obj):
        return str(obj.asignatura)
    asignatura_info.short_description = 'Clase Programada'

    # Campos de solo lectura (eliminando 'horario')
    # Permitimos la edición de 'clase_dictada', 'hora_inicio', 'hora_fin', etc., 
    # si el reporte se realiza a través de la interfaz del Admin (no recomendado).
    readonly_fields = ('asignatura', 'docente', 'fecha')

    # Deshabilitar la adición y modificación directa en el admin (se mantiene la lógica original)
    def has_add_permission(self, request):
        return False
    
    def has_change_permission(self, request, obj=None):
        return False