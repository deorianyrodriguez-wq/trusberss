from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from core.database import connect_db

admin_bp = Blueprint('admin', __name__)

# Función para verificar que seas tú (Adriana)
def is_admin():
    return session.get('user_role') == 'admin'

@admin_bp.route('/admin/panel')
def panel():
    if not is_admin():
        return "Acceso denegado.", 403

    conn = connect_db()
    cursor = conn.cursor()

    # Obtener depósitos pendientes con nombre de usuario
    pending = cursor.execute('''
        SELECT d.*, u.username FROM deposits d
        JOIN users u ON d.user_id = u.id
        WHERE d.status = 'pendiente'
    ''').fetchall()

    # Obtener todos los usuarios para gestión
    users = cursor.execute('SELECT * FROM users WHERE username != ?', (ADMIN_USER,)).fetchall()
    conn.close()

    return render_template('admin/panel.html', pending_deposits=pending, all_users=users)

@admin_bp.route('/admin/approve/<int:deposit_id>')
def approve_deposit(deposit_id):
    if not is_admin(): return "No autorizado", 403

    conn = connect_db()
    cursor = conn.cursor()

    # Obtener datos de la recarga
    deposit = cursor.execute('SELECT * FROM deposits WHERE id = ?', (deposit_id,)).fetchone()

    if deposit:
        # Sumar al capital de inversión del usuario
        cursor.execute('UPDATE users SET invested_capital = invested_capital + ? WHERE id = ?',
                       (deposit['amount'], deposit['user_id']))
        # Marcar como aprobada
        cursor.execute("UPDATE deposits SET status = 'aprobado' WHERE id = ?", (deposit_id,))
        conn.commit()
        flash("Recarga aprobada y saldo acreditado.")

    conn.close()
    return redirect(url_for('admin.panel'))

@admin_bp.route('/admin/toggle-block/<int:user_id>')
def toggle_block(user_id):
    if not is_admin(): return "No autorizado", 403

    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET is_blocked = 1 - is_blocked WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin.panel'))

@admin_bp.route('/admin/reject/<int:deposit_id>')
def reject_deposit(deposit_id):
    if not is_admin(): return "No autorizado", 403

    conn = connect_db()
    conn.execute("UPDATE deposits SET status = 'rechazado' WHERE id = ?", (deposit_id,))
    conn.commit()
    conn.close()

    flash("Depósito rechazado.")
    return redirect(url_for('admin.panel'))
