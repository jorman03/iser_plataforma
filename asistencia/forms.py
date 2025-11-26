from django import forms
from .models import Programa, Asignatura, Docente # Importamos los modelos existentes
from datetime import time, datetime, timedelta, timezone 
from django.db.models import Q

# --- Funciones de Utilidad Locales ---

def get_current_day_name():
    """Retorna el nombre del día de la semana en español (ej: 'Lunes')."""
    # Lista de días en español, alineada con los CHOICES de models.py
    dias_semana = [
        'Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'
    ]
    # weekday() retorna 0 para Lunes y 6 para Domingo
    return dias_semana[datetime.now(timezone.utc).weekday()]

# --- Formulario Principal ---

class RegistroAsistenciaForm(forms.Form):
    """
    Formulario para que un docente registre la asistencia a una clase.
    Usa una jerarquía de selección de dos pasos: Programa -> Clase Programada para Hoy.
    """

    programa = forms.ModelChoiceField(
        queryset=Programa.objects.all().order_by('nombre'), 
        label="Programa Académico",
        empty_label="Seleccione un Programa",
        widget=forms.Select(attrs={'class': 'form-control', 'required': 'true'})
    )
    
    # Este campo ahora representa la CLASE PROGRAMADA ÚNICA (Asignatura + Grupo + Día + Hora)
    # Su queryset es filtrado en __init__ para mostrar solo las clases de hoy.
    asignatura = forms.ModelChoiceField(
        queryset=Asignatura.objects.none(), # Inicialmente vacío
        label="Clase Programada (Asignatura y Grupo) de Hoy",
        empty_label="Seleccione un Programa primero",
        widget=forms.Select(attrs={'class': 'form-control', 'required': 'true'})
    )
    
    # Campos de hora manual para el registro (Se inician con la hora actual +/- 1 hora)
    now = datetime.now()
    inicio_clase_manual = forms.TimeField(
        label="Hora de Inicio Real",
        widget=forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'step': '60', 'class': 'form-control'}),
        initial=time(now.hour, now.minute).replace(second=0, microsecond=0),
    )
    termino_clase_manual = forms.TimeField(
        label="Hora de Término Real",
        widget=forms.TimeInput(format='%H:%M', attrs={'type': 'time', 'step': '60', 'class': 'form-control'}),
        initial=(now + timedelta(hours=1)).time().replace(second=0, microsecond=0),
    )

    observaciones = forms.CharField(
        label="Observaciones (Opcional)",
        required=False,
        widget=forms.Textarea(attrs={'rows': 3, 'class': 'form-control'})
    )

    def __init__(self, *args, **kwargs):
        self.docente = kwargs.pop('docente', None) # Recibimos el objeto Docente
        super().__init__(*args, **kwargs)
        
        # Obtenemos el día actual para filtrar las clases disponibles
        dia_hoy = get_current_day_name()
        
        # 1. Filtramos las asignaturas disponibles por el día actual.
        asignaturas_base_qs = Asignatura.objects.filter(dia=dia_hoy)

        # 2. Filtramos también por el docente, si se proporcionó
        # Nota: Asumo que la relación Docente-Asignatura se gestiona a través de una tabla 
        # intermedia o un campo en Asignatura que no está en el modelo proporcionado, 
        # pero para fines de este ejemplo, la lógica de filtrado es por día y programa.
        # En la práctica, necesitarías:
        # if self.docente:
        #     asignaturas_base_qs = asignaturas_base_qs.filter(docente_responsable=self.docente)

        # 3. Restaurar opciones de Asignatura si el formulario se envió con errores (POST)
        if 'programa' in self.data:
            try:
                programa_id = int(self.data.get('programa'))
                
                # Filtramos las clases programadas para hoy Y para el programa seleccionado.
                self.fields['asignatura'].queryset = asignaturas_base_qs.filter(
                    programa_id=programa_id, 
                ).order_by('nombre', 'hora_inicio', 'grupo')
                
            except (ValueError, TypeError):
                # Si el ID del programa es inválido, el queryset queda vacío
                self.fields['asignatura'].queryset = Asignatura.objects.none() 
                
        # Configuramos el queryset inicial si se renderiza por primera vez (GET)
        else:
            self.fields['asignatura'].queryset = Asignatura.objects.none()
    
    def clean(self):
        cleaned_data = super().clean()
        
        inicio = cleaned_data.get('inicio_clase_manual')
        termino = cleaned_data.get('termino_clase_manual')
        
        # Validar que la hora de inicio no sea posterior o igual a la de término
        if inicio and termino and inicio >= termino:
            self.add_error('termino_clase_manual', "La hora de término debe ser posterior a la hora de inicio.")
            
        # El campo 'programa' no es necesario en cleaned_data para el guardado posterior, 
        # ya que la 'asignatura' ya contiene el programa. Sin embargo, no lo eliminamos
        # para no interferir con la lógica de la vista que podría necesitarlo.
        
        return cleaned_data