import os
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.utils import secure_filename
from core.database import connect_db
import datetime

user_bp = Blueprint('user', __name__)

# Configuración para subir imágenes de comprobantes
UPLOAD_FOLDER = 'static/uploads/receipts'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_current_user():
    if 'user_id' not in session: return None
    conn = connect_db()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],)).fetchone()
    conn.close()
    return user

@user_bp.route('/dashboard')
def dashboard():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))
    return render_template('dashboard/index.html', user=user)

@user_bp.route('/recharge')
def recharge():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))
    return render_template('dashboard/recharge.html', user=user)

@user_bp.route('/submit-recharge', methods=['POST'])
def submit_recharge():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))

    amount = request.form.get('amount')
    file = request.files.get('screenshot')

    if file and allowed_file(file.filename):
        # Guardar la foto del comprobante
        filename = secure_filename(f"user_{user['id']}_{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}.jpg")
        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)
        file.save(os.path.join(UPLOAD_FOLDER, filename))

        # Registrar el depósito como PENDIENTE en la base de datos
        conn = connect_db()
        conn.execute('''
            INSERT INTO deposits (user_id, amount, screenshot_path, status, date)
            VALUES (?, ?, ?, 'pendiente', ?)
        ''', (user['id'], amount, filename, datetime.datetime.now()))
        conn.commit()
        conn.close()

        flash("✅ Comprobante enviado. Adriana revisará tu depósito pronto.")
        return redirect(url_for('user.history'))

    flash("❌ Error: Debes subir una imagen válida del comprobante.")
    return redirect(url_for('user.recharge'))

@user_bp.route('/withdraw', methods=['GET', 'POST'])
def withdraw():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))

    if request.method == 'POST':
        # Regla: Solo un retiro por día
        today = datetime.date.today()
        if user['last_withdrawal_date'] and datetime.datetime.strptime(user['last_withdrawal_date'], '%Y-%m-%d').date() == today:
            flash("❌ Ya has realizado un retiro hoy. Vuelve mañana.")
            return redirect(url_for('user.withdraw'))

        amount = float(request.form.get('amount'))
        pin = request.form.get('pin')

        if pin != user['withdrawal_pin']:
            flash("❌ PIN de seguridad incorrecto.")
            return redirect(url_for('user.withdraw'))

        if amount > user['withdrawable_balance']:
            flash("❌ Saldo insuficiente.")
            return redirect(url_for('user.withdraw'))

        # Comisión del 3% y registro de retiro
        fee = amount * 0.03
        final_amt = amount - fee

        conn = connect_db()
        # Actualizar el balance y la fecha del último retiro
        conn.execute('UPDATE users SET withdrawable_balance = withdrawable_balance - ?, last_withdrawal_date = ? WHERE id = ?',
                     (amount, today.strftime('%Y-%m-%d'), user['id']))
        conn.execute('INSERT INTO transactions (user_id, amount, type, status, date) VALUES (?, ?, ?, "pendiente", ?)',
                     (user['id'], -amount, f"Retiro (Neto: ${final_amt})", datetime.datetime.now()))
        conn.commit()
        conn.close()

        flash(f"✅ Solicitud de retiro enviada por ${final_amt}")
        return redirect(url_for('user.history'))

    return render_template('dashboard/withdraw.html', user=user)

@user_bp.route('/history')
def history():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))
    conn = connect_db()
    transactions = conn.execute('SELECT * FROM transactions WHERE user_id = ? ORDER BY id DESC', (user['id'],)).fetchall()
    conn.close()
    return render_template('dashboard/history.html', user=user, transactions=transactions)

@user_bp.route('/my-team')
def my_team():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))
    conn = connect_db()
    level1 = conn.execute('SELECT username, date_joined FROM users WHERE referred_by = ?', (user['id'],)).fetchall()
    conn.close()
    return render_template('dashboard/team.html', user=user, level1=level1)

@user_bp.route('/vip')
def vip():
    user = get_current_user()
    if not user: return redirect(url_for('auth.login'))
    from core.config import VIP_LEVELS
    return render_template('dashboard/vip.html', user=user, vip_levels=VIP_LEVELS)
