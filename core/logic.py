from core.database import connect_db
import datetime

def process_referral_commissions(user_id, deposit_amount):
    conn = connect_db()

    # Buscar al patrocinador (Nivel 1 - 15%)
    user = conn.execute('SELECT referred_by FROM users WHERE id = ?', (user_id,)).fetchone()

    if user and user['referred_by']:
        # Pagar 15% al nivel 1
        comm1 = deposit_amount * 0.15
        conn.execute('UPDATE users SET withdrawable_balance = withdrawable_balance + ? WHERE id = ?', (comm1, user['referred_by']))
        conn.execute('INSERT INTO transactions (user_id, amount, type, status, date) VALUES (?, ?, "Comisión Nivel 1 (15%)", "aprobado", ?)',
                     (user['referred_by'], comm1, datetime.datetime.now()))

        # Buscar al abuelo (Nivel 2 - 2%)
        referrer2 = conn.execute('SELECT referred_by FROM users WHERE id = ?', (user['referred_by'],)).fetchone()
        if referrer2 and referrer2['referred_by']:
            comm2 = deposit_amount * 0.02
            conn.execute('UPDATE users SET withdrawable_balance = withdrawable_balance + ? WHERE id = ?', (comm2, referrer2['referred_by']))
            conn.execute('INSERT INTO transactions (user_id, amount, type, status, date) VALUES (?, ?, "Comisión Nivel 2 (2%)", "aprobado", ?)',
                         (referrer2['referred_by'], comm2, datetime.datetime.now()))

            # Buscar al bisabuelo (Nivel 3 - 1%)
            referrer3 = conn.execute('SELECT referred_by FROM users WHERE id = ?', (referrer2['referred_by'],)).fetchone()
            if referrer3 and referrer3['referred_by']:
                comm3 = deposit_amount * 0.01
                conn.execute('UPDATE users SET withdrawable_balance = withdrawable_balance + ? WHERE id = ?', (comm3, referrer3['referred_by']))
                conn.execute('INSERT INTO transactions (user_id, amount, type, status, date) VALUES (?, ?, "Comisión Nivel 3 (1%)", "aprobado", ?)',
                             (referrer3['referred_by'], comm3, datetime.datetime.now()))

    conn.commit()
    conn.close()
