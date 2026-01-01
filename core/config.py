import os

class Config:
    # Clave secreta para proteger las sesiones de usuario
    SECRET_KEY = 'trusberss_secure_key_2025'

    # Ruta de la base de datos
    SQLALCHEMY_DATABASE_URI = 'sqlite:///database.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración de subida de archivos (comprobantes)
    UPLOAD_FOLDER = os.path.join('static', 'uploads', 'receipts')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Límite de 16MB por foto
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}
