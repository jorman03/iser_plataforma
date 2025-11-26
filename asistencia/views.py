from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.views import LoginView
from django.http import JsonResponse, HttpResponse
from django.db import IntegrityError
from datetime import datetime, date, time, timedelta
from django.contrib import messages
from django.urls import reverse_lazy
import io
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from django.contrib.admin.views.decorators import staff_member_required

# Importamos los modelos (Asumimos que están en .models)
from .models import RegistroAsistenciaManual, Docente, Administrador, Programa, Asignatura
from .forms import RegistroAsistenciaForm

# ----------------------------------------------------------------------
# --- Funciones de Utilidad y Permisos
# ----------------------------------------------------------------------

def get_current_day_name():
    """
    Retorna el nombre del día de la semana actual en español (ej: 'Lunes').
    Nota: Se asegura que 'Miércoles' tenga acento para la coincidencia exacta con el modelo.
    Si tu modelo usa 'Miercoles' sin acento, por favor edita esta lista.
    """
    # Usamos datetime.now().weekday() para obtener el día (0=Lunes, 6=Domingo)
    dias_espanol = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    return dias_espanol[datetime.now().weekday()]

def calcular_duracion_clase(hora_inicio, hora_fin):
    """Calcula la duración en minutos entre dos objetos time."""
    if not hora_inicio or not hora_fin:
        return 0

    dt_inicio = datetime.combine(date.min, hora_inicio)
    dt_fin = datetime.combine(date.min, hora_fin)

    # Manejar clases que cruzan la medianoche (aunque raro para este contexto)
    if dt_fin < dt_inicio:
        dt_fin += timedelta(days=1)

    duracion = dt_fin - dt_inicio
    return int(duracion.total_seconds() / 60)

def is_admin_or_superuser(user):
    """Verifica si el usuario es superusuario o tiene un rol de Administrador."""
    if user.is_superuser:
        return True
    try:
        # Verifica si el usuario tiene un perfil de Administrador asociado
        return hasattr(user, 'administrador')
    except Administrador.DoesNotExist:
        return False

admin_required = user_passes_test(is_admin_or_superuser, login_url='/login/')

# ----------------------------------------------------------------------
# --- VISTA DE LOGIN PERSONALIZADA ---
# ----------------------------------------------------------------------

class CustomLoginView(LoginView):
    template_name = 'asistencia/login.html'

    def get_success_url(self):
        user = self.request.user
        if is_admin_or_superuser(user):
            # Si es admin o superusuario, redirige al dashboard de reportes
            return reverse_lazy('reporte_admin')
        # Si es un docente regular, redirige al registro de asistencia
        return reverse_lazy('registro_asistencia')


# ----------------------------------------------------------------------
# --- VISTA PRINCIPAL DE REGISTRO DE ASISTENCIA (Docentes) ---
# ----------------------------------------------------------------------

@login_required
def registro_asistencia_view(request):
    """
    Permite a un docente registrar manualmente la asistencia a una clase.
    Aplica la lógica de tiempo de gracia y registra la duración real.
    """
    # [Resto de la lógica de Docente.DoesNotExist se mantiene...]
    try:
        # Nota: Asumo que Docente.objects.get(user=request.user) es correcto
        docente = Docente.objects.get(user=request.user)
    except Docente.DoesNotExist:
        messages.error(request, "Tu cuenta no está asociada a un perfil de Docente.")
        # Asumo que is_admin_or_superuser y redirect están disponibles
        if not is_admin_or_superuser(request.user):
            return redirect('logout')
        return redirect('reporte_admin')

    # 1. Determinar el formulario
    if request.method == 'POST':
        # Manejo de POST (Procesamiento del Formulario)
        form = RegistroAsistenciaForm(request.POST, docente=docente)

        if form.is_valid():
            asignatura_obj = form.cleaned_data['asignatura']
            inicio_manual = form.cleaned_data['inicio_clase_manual']
            termino_manual = form.cleaned_data['termino_clase_manual']
            
            # El campo se llama 'observaciones' en el formulario.
            observaciones_manuales = form.cleaned_data.get('observaciones', '').strip()
            
            # --- DEBUGGING CLAVE: Verifica los IDs antes de guardar ---
            print(f"DEBUG: Intento de registro. Docente PK: {docente.pk}, Asignatura PK: {asignatura_obj.pk}, Fecha: {date.today()}")
            print(f"DEBUG: Observaciones Manuales Capturadas: '{observaciones_manuales}'")
            # ---------------------------------------------------------

            try:
                # Obtenemos los campos de horario programado directamente de la Asignatura
                # Nota: Asumo que asignatura_obj tiene atributos hora_fin, grupo, hora_inicio
                hora_fin_programada = asignatura_obj.hora_fin
                grupo_clase = asignatura_obj.grupo

                if not hora_fin_programada:
                    messages.error(request, f"Error: La Asignatura '{asignatura_obj.nombre}' no tiene una hora de finalización programada.")
                else:
                    # Asumo que calcular_duracion_clase es una función válida
                    duracion_real = calcular_duracion_clase(inicio_manual, termino_manual)
                    mensaje_adicional = ""

                    # 1. Calcular el tiempo máximo de gracia para el registro
                    max_registro_time = datetime.combine(date.today(), hora_fin_programada) + timedelta(minutes=15)

                    # 2. REVISIÓN DE TIEMPO LÍMITE
                    if datetime.now() > max_registro_time:
                        mensaje_adicional = " ⚠️ ADVERTENCIA: Este registro se hizo **fuera del tiempo de gracia** (15 minutos después de la hora de finalización programada)."

                    # 3. Verificar si ya existe un registro hoy para esta asignatura
                    # Nota: Asumo que RegistroAsistenciaManual.objects.filter().exists() es una consulta válida
                    if RegistroAsistenciaManual.objects.filter(
                        asignatura=asignatura_obj, 
                        docente=docente, 
                        fecha=date.today()
                    ).exists():
                        messages.warning(request, f"Ya existe un registro para {asignatura_obj.nombre} hoy (Docente: {docente.user.username}). Este bloqueo es CORRECTO si la asignatura es la misma.")
                        return redirect('registro_asistencia')
                        
                    # 4. Construir la observación final
                    observacion_base = f"Clase dictada en el horario de {asignatura_obj.hora_inicio.strftime('%H:%M')} a {asignatura_obj.hora_fin.strftime('%H:%M')}."

                    if mensaje_adicional:
                        observacion_base += mensaje_adicional.strip()
                    
                    # Si el docente puso una observación, la añadimos al inicio
                    if observaciones_manuales:
                        # La observación final contiene la observación del docente, separada por '|', más la observación base.
                        observacion_final = f"{observaciones_manuales} | {observacion_base}"
                    else:
                        observacion_final = observacion_base


                    # 5. Crear el registro
                    # Nota: Asumo que RegistroAsistenciaManual.objects.create es una función válida
                    RegistroAsistenciaManual.objects.create(
                        asignatura=asignatura_obj, 
                        docente=docente,
                        fecha=date.today(),
                        hora_inicio=inicio_manual, 
                        hora_fin=termino_manual,
                        duracion_minutos=duracion_real,
                        clase_dictada=True,
                        observaciones=observacion_final # Ahora usa el texto con la observación del docente
                    )

                    # 6. Generar mensaje de éxito
                    success_message = f"✅ Asistencia registrada para {asignatura_obj.nombre} (Grupo {grupo_clase}). Duración: {duracion_real} minutos."
                    
                    if mensaje_adicional:
                        messages.warning(request, success_message + mensaje_adicional)
                    else:
                        messages.success(request, success_message + " ¡El registro se hizo a tiempo!")

                    return redirect('registro_asistencia')

            # Manejo de fallas de unicidad por concurrencia
            except IntegrityError:
                messages.warning(request, f"Error de Unicidad en BD: Ya existe un registro para {asignatura_obj.nombre} hoy. **Esto indica que la clase ya se registró o la migración de BD falló.**")
            except Exception as e:
                messages.error(request, f"Ocurrió un error al guardar: {e}")
        else:
            # Si el formulario no es válido, ya tiene errores inyectados por messages.error
            pass

    # Manejo de GET (o si POST falló)
    else:
        form = RegistroAsistenciaForm(docente=docente)
    
    # 2. Lógica para obtener registros de los últimos 7 días (SE CALCULA SIEMPRE)
    fecha_limite = date.today() - timedelta(days=7)
    # Nota: Asumo que RegistroAsistenciaManual.objects.filter().order_by().select_related() es una consulta válida
    historial_registros = RegistroAsistenciaManual.objects.filter(
        docente=docente,
        fecha__gte=fecha_limite
    ).order_by('-fecha', '-hora_inicio').select_related('asignatura', 'docente__user')
    # -----------------------------------------------------------

    # 3. Prepara el contexto
    context = {
        'form': form,
        'docente': docente,
        'hora_actual': datetime.now().strftime("%H:%M:%S"),
        'fecha_actual': date.today(),
        'dia_actual_nombre': get_current_day_name(),
        'historial_registros': historial_registros,
        'fecha_limite': fecha_limite, 
    }

    return render(request, 'asistencia/registro_asistencia.html', context)


# ----------------------------------------------------------------------
# --- Vistas AJAX
# ----------------------------------------------------------------------

@login_required
def ajax_load_asignaturas(request):
    """
    Carga asignaturas basadas en el programa seleccionado Y EL DÍA DE HOY.
    CRÍTICO: Excluye asignaturas que ya han sido registradas hoy por el docente.
    """
    programa_id = request.GET.get('programa_id')
    
    # 1. IDENTIFICAR AL DOCENTE ACTUAL
    try:
        docente = Docente.objects.get(user=request.user)
    except Docente.DoesNotExist:
        # En una vista AJAX, un error 403 o una respuesta vacía es adecuada si el perfil falta.
        return JsonResponse({'error': 'Perfil de Docente no encontrado o no válido.'}, status=403)
        
    # Obtenemos el nombre del día en español (ej: 'Lunes') para hacer coincidir con el modelo.
    dia_actual_str = get_current_day_name() 
    
    if not programa_id:
        return JsonResponse([], safe=False)

    try:
        programa_id_int = int(programa_id)

        # --- DEBUGGING DEL FILTRO DE DÍA ---
        print(f"DEBUG AJAX: Programa ID: {programa_id_int}, Día actual para filtro: '{dia_actual_str}'")
        # -----------------------------------
        
        # 2. IDENTIFICAR CLASES YA REGISTRADAS HOY POR ESTE DOCENTE
        # Obtenemos los IDs de las asignaturas que ya tienen un RegistroAsistenciaManual hoy.
        asignatura_ids_registradas_hoy = RegistroAsistenciaManual.objects.filter(
            docente=docente, 
            fecha=date.today()
        ).values_list('asignatura_id', flat=True)

        # 3. Filtrar Asignaturas por programa, día de la semana, Y EXCLUIR las registradas.
        asignaturas = list(Asignatura.objects
                            .filter(
                                programa_id=programa_id_int,
                                # FILTRO CLAVE: Usamos el nombre del día. Debe coincidir EXACTAMENTE con el campo 'dia' del modelo
                                dia=dia_actual_str 
                            )
                            # EXCLUSIÓN CRÍTICA: Quitamos las que ya tienen registro hoy.
                            .exclude(id__in=asignatura_ids_registradas_hoy) 
                            .order_by('hora_inicio') # Ordenamos por hora para mejor UX
                            .values('id', 'nombre', 'grupo', 'hora_inicio', 'hora_fin', 'aula'))

        # 4. Construir la respuesta JSON asegurando que las horas y demás campos sean STRINGS
        response_data = [
            {
                'id': a['id'],
                # Solo el nombre para la selección (sin el grupo)
                'nombre': a['nombre'], 
                
                # Campos individuales que el JS espera para el panel de detalles
                'grupo': a['grupo'] if a['grupo'] else '',
                # CRÍTICO: Aseguramos que los valores sean cadenas vacías si son None, no Time objects.
                'hora_inicio': a['hora_inicio'].strftime('%H:%M') if a['hora_inicio'] else '',
                'hora_fin': a['hora_fin'].strftime('%H:%M') if a['hora_fin'] else '',
                'aula': a['aula'] if a['aula'] else '',
            }
            for a in asignaturas
        ]
        
        # Opcional: imprimir el número de resultados para el debug
        print(f"DEBUG AJAX: {len(response_data)} asignaturas encontradas.")

        return JsonResponse(response_data, safe=False)

    except ValueError:
        # Esto ocurre si programa_id no es un entero.
        print(f"ERROR AJAX: programa_id '{programa_id}' no es un entero válido.")
        return JsonResponse([], safe=False)
    except Exception as e:
        # Manejo de cualquier otro error imprevisto (ej. AttributeError si hora_inicio fuera None inesperadamente)
        print(f"ERROR AJAX INESPERADO: {e}")
        return JsonResponse({'error': f'Error interno: {e}'}, status=500)


# ----------------------------------------------------------------------
# --- Vistas para Administradores (Reportes) ---
# ----------------------------------------------------------------------

@login_required
@staff_member_required # Asegura que solo el staff o superusuarios accedan
def reporte_admin_view(request):
    """
    Vista principal del dashboard de reportes con filtros.
    Muestra los registros de asistencia y permite filtrar por fecha, programa, etc.
    """
    resultados = RegistroAsistenciaManual.objects.none()

    # Optimizamos las listas desplegables para el formulario de filtros
    programas = Programa.objects.all().order_by('nombre')
    docentes = Docente.objects.all().select_related('user').order_by('user__last_name', 'user__first_name')
    # Opcional: Obtener solo asignaturas asociadas a registros existentes para limpiar la lista
    asignaturas = Asignatura.objects.all().order_by('nombre')

    filtros = {}

    if request.GET:
        fecha_inicio_str = request.GET.get('fecha_inicio')
        fecha_fin_str = request.GET.get('fecha_fin')
        programa_id = request.GET.get('programa')
        asignatura_id = request.GET.get('asignatura')
        docente_id = request.GET.get('docente')

        query = RegistroAsistenciaManual.objects.all()

        if fecha_inicio_str:
            try:
                fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
                query = query.filter(fecha__gte=fecha_inicio)
                filtros['fecha_inicio'] = fecha_inicio_str
            except ValueError:
                messages.error(request, "Formato de fecha de inicio inválido.")

        if fecha_fin_str:
            try:
                fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
                query = query.filter(fecha__lte=fecha_fin)
                filtros['fecha_fin'] = fecha_fin_str
            except ValueError:
                messages.error(request, "Formato de fecha de fin inválido.")

        if programa_id:
            # Filtramos por la relación asignatura__programa
            query = query.filter(asignatura__programa__id=programa_id)
            filtros['programa'] = programa_id

        if asignatura_id:
            query = query.filter(asignatura__id=asignatura_id)
            filtros['asignatura'] = asignatura_id

        if docente_id:
            query = query.filter(docente__id=docente_id)
            filtros['docente'] = docente_id

        # Optimizamos la consulta con select_related
        resultados = query.select_related(
            'docente__user',
            'asignatura__programa', # Path correcto
            'asignatura'
        ).order_by('-fecha', '-hora_inicio').distinct()


    context = {
        'programas': programas,
        'docentes': docentes,
        'asignaturas': asignaturas,
        'resultados': resultados,
        'filtros': filtros,
        'user': request.user,
    }

    return render(request, 'asistencia/dashboard_reportes.html', context)


@login_required
@staff_member_required
def reporte_pdf_view(request):
    """
    Genera un PDF con los registros de asistencia manual filtrados, incluyendo observaciones,
    que ahora contienen la observación manual del docente o la razón de la inasistencia.
    """
    buffer = io.BytesIO()
    # Reducimos los márgenes para tener más espacio para las columnas
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.5*inch, bottomMargin=0.5*inch, leftMargin=0.5*inch, rightMargin=0.5*inch)
    styles = getSampleStyleSheet()
    
    # Definimos estilos para manejar el word-wrap y la alineación
    style_normal = styles['Normal']
    style_normal_left = styles['Normal'].clone('NormalLeft')
    style_normal_left.alignment = TA_LEFT
    
    style_heading = styles['Normal'].clone('HeadingStyle')
    style_heading.fontName = 'Helvetica-Bold'
    
    elements = []

    # --- Lógica de Filtrado (Se mantiene igual) ---
    query = RegistroAsistenciaManual.objects.all().select_related(
        'docente__user',
        'asignatura',
        'asignatura__programa' # Path correcto
    ).order_by('-fecha', '-hora_inicio')

    fecha_inicio_str = request.GET.get('fecha_inicio')
    fecha_fin_str = request.GET.get('fecha_fin')
    programa_id = request.GET.get('programa')
    asignatura_id = request.GET.get('asignatura')
    docente_id = request.GET.get('docente')

    docente_nombre_filtro = ""
    programa_nombre_filtro = ""

    # Aplicar filtros
    if fecha_inicio_str:
        fecha_inicio = datetime.strptime(fecha_inicio_str, '%Y-%m-%d').date()
        query = query.filter(fecha__gte=fecha_inicio)
    if fecha_fin_str:
        fecha_fin = datetime.strptime(fecha_fin_str, '%Y-%m-%d').date()
        query = query.filter(fecha__lte=fecha_fin)
    if programa_id:
        query = query.filter(asignatura__programa__id=programa_id)
        try:
            programa_nombre_filtro = Programa.objects.get(id=programa_id).nombre
        except Programa.DoesNotExist:
            pass
    if asignatura_id:
        query = query.filter(asignatura__id=asignatura_id)
    if docente_id:
        query = query.filter(docente__id=docente_id)
        try:
            docente_obj = Docente.objects.select_related('user').get(id=docente_id)
            docente_nombre_filtro = docente_obj.user.get_full_name() or docente_obj.user.username
        except Docente.DoesNotExist:
            pass

    resultados = query.distinct()

    # --- Generación del Contenido del PDF ---
    elements.append(Paragraph("<b>Reporte Detallado de Asistencia Docente</b>", styles['h1']))
    elements.append(Spacer(1, 0.25*inch))

    # 1. Preparar los datos de la tabla
    # Se añade 'Observaciones' al encabezado
    data = [
        [
            Paragraph('<b>Docente</b>', style_heading),
            Paragraph('<b>Programa</b>', style_heading),
            Paragraph('<b>Asignatura (Grupo)</b>', style_heading),
            Paragraph('<b>Fecha</b>', style_heading),
            Paragraph('<b>Inicio (H)</b>', style_heading),
            Paragraph('<b>Fin (H)</b>', style_heading),
            Paragraph('<b>Duración (Min)</b>', style_heading),
            Paragraph('<b>Observaciones</b>', style_heading) # COLUMNA DE OBSERVACIONES
        ]
    ]

    duracion_total = 0

    for r in resultados:
        docente_nombre = r.docente.user.get_full_name() or r.docente.user.username

        try:
            # Usamos Paragraph para que el texto largo se envuelva
            asignatura_nombre = Paragraph(r.asignatura.nombre + " (" + str(r.asignatura.grupo) + ")", style_normal_left)
            programa_nombre = Paragraph(r.asignatura.programa.nombre, style_normal_left)
        except AttributeError:
            asignatura_nombre = Paragraph('Asignatura N/A', style_normal_left)
            programa_nombre = Paragraph('Programa N/A', style_normal_left)

        duracion_minutos = r.duracion_minutos
        
        # LÓGICA CLAVE: Condicional para la columna de Observaciones en el PDF
        observaciones_texto = ""
        
        if r.clase_dictada:
            # Si la clase fue dictada (asistencia registrada), mostramos la observación guardada.
            # Esta observación ahora contiene la observación manual + info de sistema.
            observaciones_texto = r.observaciones if r.observaciones else ''
        else:
            # Si la clase no fue dictada, mostramos la razón de inasistencia (asumiendo que se guardó allí)
            # En tu modelo, r.observaciones es el único campo de texto para esto.
            observaciones_texto = r.observaciones if r.observaciones else 'Clase no dictada/No registrada en horario.'
        
        observaciones_parrafo = Paragraph(observaciones_texto, style_normal_left)

        data.append([
            Paragraph(docente_nombre, style_normal_left),
            programa_nombre,
            asignatura_nombre,
            r.fecha.strftime('%Y-%m-%d'),
            r.hora_inicio.strftime('%H:%M') if r.hora_inicio else 'N/A',
            r.hora_fin.strftime('%H:%M') if r.hora_fin else 'N/A',
            str(duracion_minutos),
            observaciones_parrafo
        ])
        duracion_total += duracion_minutos

    # Fila de Total
    total_style = styles['Normal'].clone('TotalStyle')
    total_style.alignment = TA_RIGHT 
    total_style_bold = total_style.clone('TotalStyleBold')
    total_style_bold.fontName = 'Helvetica-Bold'
    
    # La fila total debe tener 8 elementos (las 8 columnas)
    data.append([
        Paragraph('<b>TOTAL:</b>', total_style_bold),
        '',
        '',
        '',
        '',
        Paragraph('<b>Minutos:</b>', total_style_bold),
        str(duracion_total),
        '' # Columna de Observaciones vacía en la fila total
    ])

    # 3. Crear la Tabla
    if len(data) > 1:
        # Los anchos de columna DEBEN sumar el ancho útil (7.5 pulgadas)
        # 0: Docente (1.1), 1: Programa (1.1), 2: Asignatura (1.1), 3: Fecha (0.7), 4: Inicio (0.5), 5: Fin (0.5), 6: Duración (0.5), 7: Observaciones (2.0)
        col_widths = [1.1*inch, 1.1*inch, 1.1*inch, 0.7*inch, 0.5*inch, 0.5*inch, 0.5*inch, 2.0*inch] 

        table = Table(data, colWidths=col_widths)

        style = TableStyle([
            # Encabezado
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#212529')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),

            # Cuerpo (Alineaciones)
            # Todo el texto de datos (Docente, Programa, Asignatura, Observaciones) a la izquierda
            ('ALIGN', (0, 1), (2, -2), 'LEFT'),
            ('ALIGN', (7, 1), (7, -2), 'LEFT'), # Observaciones también a la izquierda
            # Los campos numéricos y de fecha van centrados
            ('ALIGN', (3, 1), (6, -2), 'CENTER'), 
            
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -2), 1, colors.black),

            # Fila Total
            ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f0f0f0')),
            ('GRID', (0, -1), (-1, -1), 1, colors.black),
            # El campo total de minutos va centrado
            ('ALIGN', (6, -1), (6, -1), 'CENTER'), 
            ('SPAN', (0, -1), (4, -1)), # Unimos las primeras 5 celdas para el TOTAL:
            ('ALIGN', (0, -1), (0, -1), 'LEFT'), # Alineamos 'TOTAL:' a la izquierda del span
            ('ALIGN', (5, -1), (5, -1), 'RIGHT'), # Alineamos 'Minutos:' a la derecha
            ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ])
        table.setStyle(style)
        elements.append(table)
    else:
        elements.append(Paragraph("No se encontraron registros de asistencia para los filtros seleccionados.", styles['Normal']))

    # Construir el documento
    doc.build(elements)

    # --- Devolver la respuesta HTTP ---
    buffer.seek(0)
    filename = "reporte_asistencia"
    
    # Construimos un nombre de archivo limpio y descriptivo
    if docente_nombre_filtro:
        filename += f"_{docente_nombre_filtro.replace(' ', '_').lower()}"
    if programa_nombre_filtro:
        filename += f"_{programa_nombre_filtro.replace(' ', '_').lower()}"
        
    filename += f"_{date.today().strftime('%Y%m%d')}.pdf"

    # Limitamos la longitud del nombre del archivo si es necesario
    filename = filename[:150] # Límite arbitrario para seguridad

    response = HttpResponse(buffer, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    return response