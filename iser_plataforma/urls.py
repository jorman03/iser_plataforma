from django.contrib import admin
from django.urls import path, include 
from django.views.generic import RedirectView
from django.contrib.auth import views as auth_views 
from asistencia.views import CustomLoginView # Importamos la nueva vista

urlpatterns = [
    path('admin/', admin.site.urls),
    
    # 1. Rutas explícitas de Login y Logout:
    # Usamos la CustomLoginView, que maneja la redirección por rol.
    path('login/', CustomLoginView.as_view(), name='login'),
    
    # Definimos 'logout'
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    
    # 2. Rutas de la aplicación 'asistencia' (registro/, reporte/admin/, etc.)
    path('', include('asistencia.urls')), 
    
    # 3. Redirigir la raíz ('/') a la página de login si no hay otra coincidencia.
    path('', RedirectView.as_view(pattern_name='login', permanent=False)),
]