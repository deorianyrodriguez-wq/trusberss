import sqlite3
from core.database import connect_db
from core.config import VIP_DAILY_PROFIT # Supongamos que definimos cuánto gana cada VIP

def ejecutar_cierre_diario():
    conn = connect_db()
    cursor = conn.cursor()

    try:
        # 1. Repartir ganancias basadas en el VIP
        # Ejemplo: VIP 1 gana $0.50, VIP 2 gana $1.20, etc.
        cursor.execute('''
            UPDATE users
            SET withdrawable_balance = withdrawable_balance + 0.50
            WHERE vip_level = 1 AND is_blocked = 0
        ''')

        # 2. Reiniciar la fecha de último retiro para que puedan retirar hoy
        cursor.execute("UPDATE users SET last_withdrawal_date = NULL")

        conn.commit()
        print("✅ Cierre diario completado: Ganancias repartidas y retiros reiniciados.")
    except Exception as e:
        print(f"❌ Error en cierre diario: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    ejecutar_cierre_diario()
