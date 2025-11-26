from django.db import migrations

def set_initial_codigo(apps, schema_editor):
    # Obtenemos el modelo 'Programa' en el estado de esta migración
    Programa = apps.get_model('asistencia', 'Programa')
    
    # Buscamos y rellenamos los campos 'codigo' que estén nulos
    programas = Programa.objects.filter(codigo__isnull=True)
    
    for programa in programas:
        # Generamos un código único temporal (ej: P-1, P-2) basado en la clave primaria (pk)
        programa.codigo = f'P-{programa.pk}' 
        programa.save()

class Migration(migrations.Migration):

    dependencies = [
        ('asistencia', '0005_add_programa_codigo'),
    ]

    operations = [
        # Ejecutamos la función que rellena los códigos
        migrations.RunPython(set_initial_codigo, migrations.RunPython.noop),
    ]