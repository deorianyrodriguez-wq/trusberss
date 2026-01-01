from flask import Flask, session, redirect, url_for
from core.database import init_db
# Importamos todos los Blueprints que hemos creado
from routes.auth_routes import auth_bp
from routes.admin_routes import admin_bp
from routes.user_routes import user_bp

app = Flask(__name__)
app.secret_key = "trusberss_secure_key_2025" #

# 1. Inicializar la base de datos con tus tablas de capital y PIN
init_db() #

# 2. Registrar todas las rutas (Unir las piezas)
app.register_blueprint(auth_bp)
app.register_blueprint(admin_bp)
app.register_blueprint(user_bp)

@app.route('/')
def home():
    # Lógica de redirección inteligente
    if 'user_id' in session:
        if session.get('user_role') == 'admin':
            return redirect(url_for('admin.panel'))
        return redirect(url_for('user.dashboard'))
    return "<h1>Bienvenido a Trusberss</h1><p>Sistema en línea. <a href='/login'>Entrar</a></p>"

if __name__ == "__main__":
    app.run(debug=True, port=5000)
