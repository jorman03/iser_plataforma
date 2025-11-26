# asistencia/backends.py

from django.contrib.auth import get_user_model
from django.contrib.auth.backends import ModelBackend

class EmailAuthBackend(ModelBackend):
    """
    Backend de autenticación personalizado.
    Permite iniciar sesión usando el email en lugar del username.
    """
    def authenticate(self, request, username=None, password=None, **kwargs):
        # 1. Busca si el valor ingresado coincide con un email.
        UserModel = get_user_model()
        try:
            # Usa el campo 'username' para buscar por 'email'
            user = UserModel.objects.get(email=username) 
        except UserModel.DoesNotExist:
            # Si no encuentra un email, intenta autenticar con el username normal (por si acaso)
            try:
                user = UserModel.objects.get(username=username)
            except UserModel.DoesNotExist:
                return None # No se encontró por email ni por username.

        # 2. Verifica la contraseña
        if user.check_password(password):
            return user
        return None

    def get_user(self, user_id):
        # Función estándar para recuperar el usuario por ID
        try:
            return get_user_model().objects.get(pk=user_id)
        except get_user_model().DoesNotExist:
            return None