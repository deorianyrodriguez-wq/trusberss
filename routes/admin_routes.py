from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from core.supabase_client import supabase

admin_bp = Blueprint('admin', __name__)

def is_admin():
    return session.get('user_role') == 'admin'

@admin_bp.route('/admin/panel')
def panel():
    if not is_admin():
        return "Acceso denegado.", 403

    # Obtener todas las transacciones pendientes (recargas y retiros)
    pending_transactions_res = supabase.table('transactions').select('*, profiles(username)').eq('status', 'pending').execute()

    # Obtener todos los usuarios
    all_users_res = supabase.table('profiles').select('*').neq('id', session.get('user_id')).execute() # Excluir al admin

    return render_template('admin/panel.html',
                           pending_transactions=pending_transactions_res.data,
                           all_users=all_users_res.data)

@admin_bp.route('/admin/approve_transaction/<int:tx_id>')
def approve_transaction(tx_id):
    if not is_admin(): return "No autorizado", 403

    # Obtener la transacción
    tx_res = supabase.table('transactions').select('*').eq('id', tx_id).single().execute()
    if not tx_res.data:
        flash("❌ Transacción no encontrada.")
        return redirect(url_for('admin.panel'))

    tx = tx_res.data
    user_id = tx['user_id']

    if tx['type'] == 'deposit':
        # 1. Añadir el monto del depósito al balance retirable
        profile_res = supabase.table('profiles').select('withdrawable_balance, invested_capital').eq('id', user_id).single().execute()
        current_withdrawable = profile_res.data['withdrawable_balance']
        current_invested = profile_res.data['invested_capital']

        new_withdrawable = current_withdrawable + tx['amount']
        supabase.table('profiles').update({'withdrawable_balance': new_withdrawable}).eq('id', user_id).execute()

        # 2. Asignar el nivel VIP y mover el costo a capital invertido
        vip_level_res = supabase.table('vip_levels').select('level, cost').lte('cost', new_withdrawable).order('level', desc=True).limit(1).execute()
        if vip_level_res.data:
            vip_level = vip_level_res.data[0]['level']
            vip_cost = vip_level_res.data[0]['cost']

            final_withdrawable = new_withdrawable - vip_cost
            final_invested = current_invested + vip_cost

            supabase.table('profiles').update({
                'vip_level': vip_level,
                'withdrawable_balance': final_withdrawable,
                'invested_capital': final_invested
            }).eq('id', user_id).execute()

        # 3. Pagar comisiones de referidos
        referrals_res = supabase.table('referrals').select('referrer_id, level').eq('referred_id', user_id).execute()
        if referrals_res.data:
            for ref in referrals_res.data:
                commission_rate = 0.15 if ref['level'] == 1 else (0.02 if ref['level'] == 2 else 0.01)
                commission = tx['amount'] * commission_rate

                # Actualizar el balance retirable del referente
                ref_profile_res = supabase.table('profiles').select('withdrawable_balance').eq('id', ref['referrer_id']).single().execute()
                new_ref_balance = ref_profile_res.data['withdrawable_balance'] + commission
                supabase.table('profiles').update({'withdrawable_balance': new_ref_balance}).eq('id', ref['referrer_id']).execute()

                # Actualizar la comisión ganada en la tabla de referidos
                supabase.table('referrals').update({'commission_earned': commission}).eq('referrer_id', ref['referrer_id']).eq('referred_id', user_id).execute()


    # Marcar la transacción como aprobada
    supabase.table('transactions').update({'status': 'approved'}).eq('id', tx_id).execute()
    flash(f"✅ Transacción #{tx_id} aprobada.")
    return redirect(url_for('admin.panel'))


@admin_bp.route('/admin/reject_transaction/<int:tx_id>')
def reject_transaction(tx_id):
    if not is_admin(): return "No autorizado", 403

    supabase.table('transactions').update({'status': 'rejected'}).eq('id', tx_id).execute()
    flash(f"❌ Transacción #{tx_id} rechazada.")
    return redirect(url_for('admin.panel'))


@admin_bp.route('/admin/toggle_block/<uuid:user_id>')
def toggle_block(user_id):
    if not is_admin(): return "No autorizado", 403

    user_res = supabase.table('profiles').select('is_blocked').eq('id', user_id).single().execute()
    if user_res.data:
        new_status = not user_res.data['is_blocked']
        supabase.table('profiles').update({'is_blocked': new_status}).eq('id', user_id).execute()
        flash(f"✅ Usuario {'bloqueado' if new_status else 'desbloqueado'}.")

    return redirect(url_for('admin.panel'))


@admin_bp.route('/admin/update_balance/<uuid:user_id>', methods=['POST'])
def update_balance(user_id):
    if not is_admin(): return "No autorizado", 403

    new_balance = float(request.form.get('new_balance'))
    supabase.table('profiles').update({'balance': new_balance}).eq('id', user_id).execute()
    flash(f"💰 Balance del usuario actualizado.")
    return redirect(url_for('admin.panel'))
