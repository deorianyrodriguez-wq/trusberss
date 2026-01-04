from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from core.supabase_client import supabase
import datetime

user_bp = Blueprint('user', __name__)

def get_current_user():
    if 'user_id' not in session:
        return None

    user_id = session['user_id']
    try:
        # Obtener datos del perfil del usuario desde Supabase
        res = supabase.table('profiles').select('*').eq('id', user_id).single().execute()
        return res.data
    except Exception as e:
        flash(f"Error al obtener datos del usuario: {e}")
        return None

@user_bp.route('/dashboard')
def dashboard():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    # Obtener los planes VIP desde Supabase
    vip_plans_res = supabase.table('vip_levels').select('*').order('level').execute()

    return render_template('dashboard/dashboard.html', user=user, vip_plans=vip_plans_res.data)

@user_bp.route('/team')
def team():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    # Obtener referidos de los 3 niveles
    referrals_res = supabase.table('referrals').select('level, referred_id').eq('referrer_id', user['id']).execute()

    referrals_data = {'level1': [], 'level2': [], 'level3': []}
    if referrals_res.data:
        for ref in referrals_res.data:
            profile_res = supabase.table('profiles').select('username, vip_level').eq('id', ref['referred_id']).single().execute()
            if profile_res.data:
                is_valid = profile_res.data['vip_level'] > 0
                referrals_data[f"level{ref['level']}"].append({
                    'username': profile_res.data['username'],
                    'is_valid': is_valid
                })

    referral_link = f"{request.host_url}register?ref={user['referral_code']}"

    return render_template('dashboard/team.html', user=user, referrals=referrals_data, referral_link=referral_link)


@user_bp.route('/orders')
def orders():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    # Obtener el nivel VIP del usuario para calcular sus ganancias
    vip_level_res = supabase.table('vip_levels').select('daily_earning').eq('level', user['vip_level']).single().execute()
    daily_benefit = vip_level_res.data['daily_earning'] if vip_level_res.data else 0

    # Lógica para verificar si el usuario puede recolectar hoy
    today = datetime.date.today()
    earnings_today_res = supabase.table('earnings').select('id').eq('user_id', user['id']).eq('date', today).execute()
    can_collect = not earnings_today_res.data

    return render_template('dashboard/orders.html',
                           user=user,
                           daily_benefit=daily_benefit,
                           total_earnings=user['balance'],
                           can_collect=can_collect)

@user_bp.route('/collect-earnings', methods=['POST'])
def collect_earnings():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    # Obtener el nivel VIP del usuario
    vip_level_res = supabase.table('vip_levels').select('daily_earning').eq('level', user['vip_level']).single().execute()
    if not vip_level_res.data:
        flash("❌ No tienes un nivel VIP activo.")
        return redirect(url_for('user.orders'))

    daily_earning = vip_level_res.data['daily_earning']
    today = datetime.date.today()

    # Verificar que no se haya recolectado hoy
    earnings_today_res = supabase.table('earnings').select('id').eq('user_id', user['id']).eq('date', today).execute()
    if earnings_today_res.data:
        flash("❌ Ya has recolectado tus ganancias de hoy.")
        return redirect(url_for('user.orders'))

    # Añadir las ganancias al balance retirable del usuario y registrar la ganancia
    new_balance = user['withdrawable_balance'] + daily_earning
    supabase.table('profiles').update({'withdrawable_balance': new_balance}).eq('id', user['id']).execute()
    supabase.table('earnings').insert({'user_id': user['id'], 'amount': daily_earning, 'date': str(today)}).execute()

    flash(f"✅ Has recolectado ${daily_earning} exitosamente.")
    return redirect(url_for('user.orders'))


@user_bp.route('/profile')
def profile():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))
    return render_template('dashboard/profile.html', user=user)

@user_bp.route('/save-withdrawal-account', methods=['POST'])
def save_withdrawal_account():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    usdt_wallet = request.form.get('usdt_wallet')
    bank_account = request.form.get('bank_account')

    supabase.table('profiles').update({
        'usdt_wallet': usdt_wallet,
        'bank_account': bank_account
    }).eq('id', user['id']).execute()

    flash("✅ Datos de retiro guardados.")
    return redirect(url_for('user.profile'))

@user_bp.route('/recharge', methods=['GET'])
def recharge():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))
    return render_template('dashboard/recharge.html', user=user)

@user_bp.route('/recharge-step2', methods=['POST'])
def recharge_step2():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    amount = request.form.get('amount')
    payment_method = request.form.get('payment_method')

    return render_template('dashboard/recharge_proof.html', user=user, amount=amount, payment_method=payment_method)

@user_bp.route('/submit-recharge', methods=['POST'])
def submit_recharge():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    amount = float(request.form.get('amount'))
    payment_method = request.form.get('payment_method')
    proof_file = request.files.get('proof')

    if not proof_file:
        flash("❌ Debes subir un comprobante de pago.")
        return redirect(url_for('user.recharge'))

    # Aplicar bono si es USDT
    if payment_method == 'usdt':
        amount *= 1.05

    try:
        # Subir el comprobante a Supabase Storage
        file_path = f"proofs/{user['id']}_{datetime.datetime.now().timestamp()}"
        supabase.storage.from_('proofs').upload(file_path, proof_file.read())
        proof_url = supabase.storage.from_('proofs').get_public_url(file_path)

        # Crear la transacción en la base de datos
        supabase.table('transactions').insert({
            'user_id': user['id'],
            'type': 'deposit',
            'amount': amount,
            'status': 'pending',
            'payment_method': payment_method,
            'proof_url': proof_url
        }).execute()

        flash("✅ Tu solicitud de recarga ha sido enviada. Será revisada por un administrador.")
        return redirect(url_for('user.dashboard'))

    except Exception as e:
        flash(f"❌ Error al enviar la recarga: {e}")
        return redirect(url_for('user.recharge'))

@user_bp.route('/withdraw', methods=['GET'])
def withdraw():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))
    return render_template('dashboard/withdraw.html', user=user)

@user_bp.route('/submit-withdrawal', methods=['POST'])
def submit_withdrawal():
    user = get_current_user()
    if not user:
        return redirect(url_for('auth.login'))

    amount = float(request.form.get('amount'))
    withdrawal_method = request.form.get('withdrawal_method')

    # Validaciones
    now = datetime.datetime.now().time()
    if not (datetime.time(12, 0) <= now <= datetime.time(17, 0)):
        flash("❌ Los retiros solo se pueden realizar entre las 12:00 PM y las 5:00 PM.")
        return redirect(url_for('user.withdraw'))

    today = datetime.date.today()
    last_withdrawal_res = supabase.table('transactions').select('id').eq('user_id', user['id']).eq('type', 'withdrawal').gte('created_at', today).execute()
    if last_withdrawal_res.data:
        flash("❌ Ya has realizado un retiro hoy.")
        return redirect(url_for('user.withdraw'))

    if amount > user['withdrawable_balance']:
        flash("❌ No tienes suficiente saldo para retirar.")
        return redirect(url_for('user.withdraw'))

    if amount < 100:
        flash("❌ El monto mínimo de retiro es de $100.")
        return redirect(url_for('user.withdraw'))

    # Aplicar comisión
    commission = amount * 0.05
    final_amount = amount - commission

    # Actualizar el balance del usuario
    new_balance = user['withdrawable_balance'] - amount
    supabase.table('profiles').update({'withdrawable_balance': new_balance}).eq('id', user['id']).execute()

    # Crear la transacción de retiro
    supabase.table('transactions').insert({
        'user_id': user['id'],
        'type': 'withdrawal',
        'amount': final_amount,
        'status': 'pending',
        'payment_method': withdrawal_method
    }).execute()

    flash(f"✅ Tu solicitud de retiro de ${final_amount} ha sido enviada.")
    return redirect(url_for('user.dashboard'))
