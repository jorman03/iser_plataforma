from datetime import date, time
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Días de la semana para los CHOICES
DIA_CHOICES = [
    ('Lunes', 'Lunes'),
    ('Martes', 'Martes'),
    ('Miércoles', 'Miércoles'),
    ('Jueves', 'Jueves'),
    ('Viernes', 'Viernes'),
    ('Sábado', 'Sábado'),
    ('Domingo', 'Domingo'),
]

# --- Modelos de Catálogo ---

class Programa(models.Model):
    codigo = models.CharField(max_length=10, unique=True, verbose_name="Código del Programa")
    nombre = models.CharField(max_length=100, unique=True, verbose_name="Programa Académico")
    
    class Meta:
        verbose_name_plural = "Programas"
        
    def __str__(self):
        return self.nombre

class Docente(models.Model):
    # Docente: Relación con User.
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)
    
    # Un docente puede estar en varios programas (Relación ManyToMany)
    programas = models.ManyToManyField(Programa, related_name='docentes_asignados', verbose_name="Programas Asignados", blank=True)
    
    class Meta:
        verbose_name_plural = "Docentes"
        
    def __str__(self):
        return self.user.get_full_name() or self.user.username

class Administrador(models.Model):
    # Administrador: Rol para gestionar reportes.
    user = models.OneToOneField(User, on_delete=models.CASCADE, primary_key=True)

    class Meta:
        verbose_name_plural = "Administradores"
        
    def __str__(self):
        return f"Admin: {self.user.get_full_name() or self.user.username}"


class Asignatura(models.Model):
    """
    IMPORTANTE: Este modelo representa un ESPACIO DE CLASE PROGRAMADO recurrente 
    (ej: "Cálculo I, Grupo A, Lunes 8:00-10:00 AM"). 
    La asignación de Docente y el Período Académico se manejan en las vistas 
    o en la tabla de Registro de Asistencia.
    """
    # ----------------------------------------------------
    # CAMPOS DE LA PLANTILLA DEL CURSO
    # ----------------------------------------------------
    programa = models.ForeignKey(Programa, on_delete=models.CASCADE, verbose_name="Programa")
    codigo = models.CharField(max_length=10, verbose_name="Código de Asignatura")
    nombre = models.CharField(max_length=100, verbose_name="Nombre de la Asignatura")
    
    semestre_curricular = models.CharField(
        max_length=20, 
        verbose_name="Semestre Curricular (Nivel)",
        help_text="Semestre de la carrera al que pertenece la asignatura (ej: 1, 5, V)."
    )

    # ----------------------------------------------------
    # CAMPOS DE HORARIO (MOVIDOS DE HorarioAsignatura)
    # ----------------------------------------------------
    grupo = models.CharField(max_length=10, verbose_name="Grupo")
    
    # Campo Eliminado: periodo_academico (Se maneja en vistas HTML/lógica)
    
    dia = models.CharField(max_length=10, choices=DIA_CHOICES, verbose_name="Día de la semana") 
    hora_inicio = models.TimeField(verbose_name="Hora de inicio programada")
    hora_fin = models.TimeField(verbose_name="Hora de fin programada")
    aula = models.CharField(max_length=50, verbose_name="Salón/Aula")
    
    # Campo Eliminado: docente_responsable
    
    class Meta:
        # La clave es la combinación que define el horario recurrente (sin docente ni periodo)
        unique_together = (
            'programa', 
            'codigo', 
            'grupo', 
            'dia', 
            'hora_inicio'
        )
        verbose_name_plural = "Clases Programadas (Esqueleto)" 
        
    def __str__(self):
        return (
            f"{self.nombre} (Grupo {self.grupo}) - {self.dia} "
            f"{self.hora_inicio.strftime('%H:%M')} a {self.hora_fin.strftime('%H:%M')}"
        )


# --- Modelo de Registro de Asistencia ---

class RegistroAsistenciaManual(models.Model):
    """
    Registro detallado de la asistencia manual realizada por el docente.
    """
    # El docente que registró la asistencia (quien impartió la clase) sigue siendo necesario.
    docente = models.ForeignKey(
        'Docente', 
        on_delete=models.CASCADE, 
        help_text="Docente que realizó el registro y quien impartió la clase."
    )
    
    # La FK apunta al esqueleto de clase programada (Asignatura)
    asignatura = models.ForeignKey(
        'Asignatura', 
        on_delete=models.CASCADE, 
        help_text="Clase programada (Esqueleto de horario/grupo) a la que corresponde el registro."
    )
    
    fecha = models.DateField(default=date.today)
    
    # Tiempos reales de la clase (pueden diferir del horario programado)
    hora_inicio = models.TimeField(default=time(0, 0))
    hora_fin = models.TimeField(default=time(0, 0))
    duracion_minutos = models.IntegerField(default=0)
    
    clase_dictada = models.BooleanField(default=True, help_text="Indica si la clase se dictó.")
    observaciones = models.TextField(blank=True, null=True)

    class Meta:
        verbose_name = "Registro de Asistencia Manual"
        verbose_name_plural = "Registros de Asistencia Manual"
        # La unicidad ahora se basa en (Docente que imparte, Clase programada, Fecha)
        unique_together = ('docente', 'asignatura', 'fecha')

    def __str__(self):
        return f"Asistencia de {self.docente} para {self.asignatura.nombre} el {self.fecha}"