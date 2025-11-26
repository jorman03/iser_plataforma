"""
Django settings for iser_plataforma project.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Configuración de Seguridad
SECRET_KEY = 'django-insecure-3!iuursqlhb9%w#eah-&@tby&7tz_6(4)54#y!zm7ip6fp@w3q'
DEBUG = True
ALLOWED_HOSTS = []


# Definición de Aplicaciones
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'asistencia.apps.AsistenciaConfig', # Aplicación principal
    'django_extensions',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'iser_plataforma.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates')], 
        'APP_DIRS': True, # Busca en "asistencia/templates/"
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'iser_plataforma.wsgi.application'


# Base de Datos (MySQL) - ¡REVISA TUS CREDENCIALES AQUI!
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql', 
        'NAME': 'iser_asistencia', 
        'USER': 'root', 
        'PASSWORD': 'Auddin1', 
        'HOST': 'localhost', 
        'PORT': '3306', 
    }
}


# Validaciones de Contraseña (configuración estándar)
AUTH_PASSWORD_VALIDATORS = [
    # ... (contenido omitido por brevedad) ...
]


# Internacionalización
LANGUAGE_CODE = 'es-es' # Cambiado a español para consistencia
TIME_ZONE = 'America/Bogota' # Zona horaria ajustada (ajusta si es necesario)
USE_I18N = True
USE_TZ = True


# Archivos estáticos
STATIC_URL = 'static/'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'


# Backend de Autenticación (Permite login con email o username)
AUTHENTICATION_BACKENDS = [
    'asistencia.backends.EmailAuthBackend', # Nuestro backend para Email
    'django.contrib.auth.backends.ModelBackend',
]

# --- CONFIGURACIÓN DE REDIRECCIÓN DE AUTENTICACIÓN (UNIFICADA) ---

LOGOUT_REDIRECT_URL = '/login/' 
LOGIN_URL = '/login/'