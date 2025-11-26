import random
from datetime import time, timedelta
from django.contrib.auth.models import User
from django.utils import timezone
from django.db import transaction

# Importaciones de modelos necesarios para la estructura
from asistencia.models import Programa, Asignatura, Docente, RegistroAsistenciaManual 

# --- CONSTANTES DE DATOS (Mismo contenido) ---

PROGRAMAS_LIST = [
    {'nombre': 'Tecnología en Gestión de Redes y Sistemas Teleinformáticos', 'codigo': 'TGRST'},
    {'nombre': 'Tecnología en Procesos Agroindustriales', 'codigo': 'TPAI'},
    {'nombre': 'Tecnología en Producción Agropecuaria', 'codigo': 'TPROA'},
    {'nombre': 'Tecnología en Gestión Industrial', 'codigo': 'TGI'},
    {'nombre': 'Tecnología en Gestión Empresarial', 'codigo': 'TGE'},
    {'nombre': 'Tecnología en Gestión y Construcción de Obras Civiles', 'codigo': 'TGCOC'},
    {'nombre': 'Tecnología en Gestión de Mercadeo', 'codigo': 'TGM'},
    {'nombre': 'Técnica Profesional en Seguridad y Salud en el Trabajo', 'codigo': 'TPSST'},
]

ASIGNATURAS_PROGRAMADAS = [
    # 1. TGRST
    {
        'nombre': 'Matemática Aplicada', 'codigo': 'TGRST-101', 'programa': 'Tecnología en Gestión de Redes y Sistemas Teleinformáticos', 
        'semestre_curricular': '1', 'grupo': 'A', 'dia': 'Lunes', 
        'hora_inicio': time(10, 0), 'hora_fin': time(12, 0), 'aula': 'B-301'
    },
    {
        'nombre': 'Lógica Computacional', 'codigo': 'TGRST-102', 'programa': 'Tecnología en Gestión de Redes y Sistemas Teleinformáticos', 
        'semestre_curricular': '1', 'grupo': 'B', 'dia': 'Miércoles', 
        'hora_inicio': time(8, 0), 'hora_fin': time(10, 0), 'aula': 'B-301'
    },
    {
        'nombre': 'Redes Inalámbricas', 'codigo': 'TGRST-402', 'programa': 'Tecnología en Gestión de Redes y Sistemas Teleinformáticos', 
        'semestre_curricular': '4', 'grupo': 'Noche', 'dia': 'Martes', 
        'hora_inicio': time(18, 30), 'hora_fin': time(20, 30), 'aula': 'L-201'
    },
    
    # 2. TPAI
    {
        'nombre': 'Microbiología', 'codigo': 'TPAI-201', 'programa': 'Tecnología en Procesos Agroindustriales', 
        'semestre_curricular': '2', 'grupo': 'A', 'dia': 'Jueves', 
        'hora_inicio': time(8, 0), 'hora_fin': time(10, 0), 'aula': 'LAB-MICRO'
    },
    {
        'nombre': 'Inocuidad en Procesos', 'codigo': 'TPAI-303', 'programa': 'Tecnología en Procesos Agroindustriales', 
        'semestre_curricular': '3', 'grupo': 'A', 'dia': 'Viernes', 
        'hora_inicio': time(10, 0), 'hora_fin': time(12, 0), 'aula': 'B-105'
    },
    
    # 3. TGI
    {
        'nombre': 'Gestión de la Producción', 'codigo': 'TGI-301', 'programa': 'Tecnología en Gestión Industrial', 
        'semestre_curricular': '3', 'grupo': 'A', 'dia': 'Lunes', 
        'hora_inicio': time(14, 0), 'hora_fin': time(16, 0), 'aula': 'S-401'
    },
    {
        'nombre': 'Dibujo Técnico', 'codigo': 'TGI-101', 'programa': 'Tecnología en Gestión Industrial', 
        'semestre_curricular': '1', 'grupo': 'B', 'dia': 'Miércoles', 
        'hora_inicio': time(18, 0), 'hora_fin': time(20, 0), 'aula': 'D-203'
    },

    # 4. TGE
    {
        'nombre': 'Contabilidad General', 'codigo': 'TGE-101', 'programa': 'Tecnología en Gestión Empresarial', 
        'semestre_curricular': '1', 'grupo': 'A', 'dia': 'Martes', 
        'hora_inicio': time(7, 0), 'hora_fin': time(9, 0), 'aula': 'A-101'
    },
    {
        'nombre': 'Derecho Comercial', 'codigo': 'TGE-401', 'programa': 'Tecnología en Gestión Empresarial', 
        'semestre_curricular': '4', 'grupo': 'Noche', 'dia': 'Jueves', 
        'hora_inicio': time(19, 0), 'hora_fin': time(21, 0), 'aula': 'A-102'
    },

    # 5. TGCOC
    {
        'nombre': 'Topografía', 'codigo': 'TGCOC-102', 'programa': 'Tecnología en Gestión y Construcción de Obras Civiles', 
        'semestre_curricular': '1', 'grupo': 'A', 'dia': 'Miércoles', 
        'hora_inicio': time(14, 0), 'hora_fin': time(16, 0), 'aula': 'C-205'
    },
    {
        'nombre': 'Materiales de Construcción', 'codigo': 'TGCOC-201', 'programa': 'Tecnología en Gestión y Construcción de Obras Civiles', 
        'semestre_curricular': '2', 'grupo': 'A', 'dia': 'Jueves', 
        'hora_inicio': time(10, 0), 'hora_fin': time(12, 0), 'aula': 'LAB-CONST'
    },

    # 6. TGM
    {
        'nombre': 'Introducción al Mercadeo', 'codigo': 'TGM-201', 'programa': 'Tecnología en Gestión de Mercadeo', 
        'semestre_curricular': '2', 'grupo': 'A', 'dia': 'Viernes', 
        'hora_inicio': time(14, 0), 'hora_fin': time(16, 0), 'aula': 'B-302'
    },
    
    # 7. TPSST
    {
        'nombre': 'Riesgos Laborales', 'codigo': 'TPSST-301', 'programa': 'Técnica Profesional en Seguridad y Salud en el Trabajo', 
        'semestre_curricular': '3', 'grupo': 'A', 'dia': 'Martes', 
        'hora_inicio': time(10, 0), 'hora_fin': time(12, 0), 'aula': 'C-103'
    },
]


@transaction.atomic
def seed_data():
    """
    Función que limpia y carga los datos de prueba del ISER (Corregida la asignación de Asignatura). 
    Se ejecuta dentro del shell de Django.
    """
    print("--- Iniciando Carga de Datos ISER (Estructura de Programas Completa) ---")
    print("1. Limpiando datos existentes...")
    
    # 1. Limpieza de Registros y Docentes Mock
    RegistroAsistenciaManual.objects.all().delete() 
    # Mantenemos la limpieza del Docente y User, ya que se usan para la FK en RegistroAsistenciaManual
    Docente.objects.filter(user__username='profesor.iser').delete()
    User.objects.filter(username='profesor.iser').delete() 

    # 2. Limpieza de Catálogos (Deben ir al final para romper FKs)
    Asignatura.objects.all().delete()
    Programa.objects.all().delete()
    
    print("    ✅ Limpieza de modelos clave completada.")
    
    # --- CREACIÓN DE USUARIO Y DOCENTE BASE ---
    print("\n2. Creando Usuario y Perfil Docente Principal...")
    
    # 1. Crear el usuario de Django
    user_profesor, created_user = User.objects.get_or_create(
        username='profesor.iser', 
        defaults={'email': 'profesor@iser.edu.co', 'first_name': 'Juan', 'last_name': 'Perez', 'is_staff': True}
    )
    user_profesor.set_password('12345')
    user_profesor.save()

    # 2. Crear el perfil Docente. (Corregido en el paso anterior para evitar FieldError 'nombre')
    docente, created_docente = Docente.objects.get_or_create(
        user=user_profesor, 
        defaults={'nombre': user_profesor.get_full_name()} if hasattr(Docente, 'nombre') else {}
    )

    if created_docente and hasattr(Docente, 'nombre'):
        docente.nombre = user_profesor.get_full_name()
        docente.save()


    print("    ✅ Docente 'profesor.iser' creado/verificado. Contraseña: 12345.")

    # --- CREACIÓN DE PROGRAMAS Y ASIGNATURAS ---

    # 3. Programas
    print("\n3. Creando Todos los Programas Académicos (ISER)...")
    programas_map = {}
    for item in PROGRAMAS_LIST:
        programa, created = Programa.objects.get_or_create(
            codigo=item['codigo'],
            defaults={'nombre': item['nombre']}
        )
        programas_map[item['nombre']] = programa 
    print(f"    ✅ {len(programas_map)} Programas creados/verificados.")

    # 4. Asignaturas Programadas (Esqueletos de Horario)
    print("\n4. Creando Asignaturas Programadas con Grupos A, B, Noche...")
    
    asignaturas_creadas = {}
    
    for item in ASIGNATURAS_PROGRAMADAS:
        programa_obj = programas_map.get(item['programa'])
        if not programa_obj: continue
        
        # Defaults estándar, SIN campo 'docente'
        asignatura_defaults = {
            'nombre': item['nombre'], 
            'semestre_curricular': item['semestre_curricular'],
            'hora_fin': item['hora_fin'],
            'aula': item['aula'],
            # ELIMINADO: 'docente': docente,
        }
        
        # Usamos unique_together para get_or_create: (programa, codigo, grupo, dia, hora_inicio)
        asignatura, created = Asignatura.objects.get_or_create(
            programa=programa_obj,
            codigo=item['codigo'],
            grupo=item['grupo'],
            dia=item['dia'],
            hora_inicio=item['hora_inicio'],
            defaults=asignatura_defaults
        )
        
        # Almacenamos la instancia con una clave única para referencia posterior
        key = f"{item['codigo']}-{item['grupo']}-{item['dia']}"
        asignaturas_creadas[key] = asignatura
    
    print(f"    ✅ {len(asignaturas_creadas)} Clases Programadas (con grupos simplificados) creadas.")


    # --- CREACIÓN DE REGISTROS DE ASISTENCIA MANUAL DE PRUEBA ---
    
    print("\n5. Creando Registros de Asistencia de Prueba...")
    
    hoy = timezone.now().date()
    
    # NOTA: Los Registros de Asistencia Manual SÍ deben tener 'docente' y 'asignatura'.
    
    # 1. Registro Contabilidad General (Grupo A - Martes) - Clase Normal
    # Clave: TGE-101-A-Martes
    asignatura_contabilidad = asignaturas_creadas.get('TGE-101-A-Martes')
    if asignatura_contabilidad:
        RegistroAsistenciaManual.objects.create(
            asignatura=asignatura_contabilidad, 
            docente=docente,
            fecha=hoy - timedelta(days=random.randint(10, 15)),
            hora_inicio=time(7, 0, 0),
            hora_fin=time(8, 58, 0),
            duracion_minutos=118,
            observaciones="Clase normal. Revisión del ciclo contable y ejercicios prácticos.",
            clase_dictada=True,
        )
    
    # 2. Registro Topografía (Grupo A - Miércoles) - Clase Corta (por lluvia)
    # Clave: TGCOC-102-A-Miércoles
    asignatura_topo = asignaturas_creadas.get('TGCOC-102-A-Miércoles')
    if asignatura_topo:
        RegistroAsistenciaManual.objects.create(
            asignatura=asignatura_topo, 
            docente=docente,
            fecha=hoy - timedelta(days=random.randint(3, 5)),
            hora_inicio=time(14, 0, 0),
            hora_fin=time(15, 0, 0),
            duracion_minutos=60,
            observaciones="Práctica de campo suspendida por lluvia. Se dictó teoría básica de replanteo en aula.",
            clase_dictada=True,
        )

    # 3. Registro Redes Inalámbricas (Grupo Noche - Martes) - Clase cancelada
    # Clave: TGRST-402-Noche-Martes
    asignatura_redes = asignaturas_creadas.get('TGRST-402-Noche-Martes')
    if asignatura_redes:
        RegistroAsistenciaManual.objects.create(
            asignatura=asignatura_redes, 
            docente=docente,
            fecha=hoy - timedelta(days=random.randint(1, 2)),
            hora_inicio=time(18, 30, 0),
            hora_fin=time(18, 30, 0), # Duración cero
            duracion_minutos=0,
            observaciones="Clase cancelada por pico de salud del docente. Reprogramada para el próximo jueves.",
            clase_dictada=False,
        )

    print(f"    ✅ {RegistroAsistenciaManual.objects.count()} Registros de asistencia de prueba creados.")
    
    print("\n--- Proceso Finalizado. Resumen de Modelos ---")
    print(f"Total Programas: {Programa.objects.count()}")
    print(f"Total Asignaturas Programadas: {Asignatura.objects.count()}")
    print(f"Total Registros de Asistencia: {RegistroAsistenciaManual.objects.count()}")