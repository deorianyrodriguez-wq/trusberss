from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from core.database import connect_db
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = generate_password_hash(request.form.get('password'))
        referrer_id = request.form.get('referrer_id') # Captura el link de invitado

        conn = connect_db()
        try:
            conn.execute('INSERT INTO users (username, email, password, referred_by) VALUES (?, ?, ?, ?)',
                         (username, email, password, referrer_id if referrer_id else None))
            conn.commit()
            flash("✅ Cuenta creada. Inicia sesión.")
            return redirect(url_for('auth.login'))
        except:
            flash("❌ El usuario o correo ya existen.")
        finally:
            conn.close()

    return render_template('auth/register.html')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        conn = connect_db()
        user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['user_role'] = 'admin' if user['username'] == 'admin' else 'user'
            return redirect(url_for('user.dashboard'))

        flash("❌ Credenciales incorrectas.")
    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('auth.login'))
