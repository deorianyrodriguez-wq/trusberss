import pytest
from core.database import connect_db, init_db
from core.logic import process_referral_commissions
import os

# Setup de la base de datos para las pruebas
@pytest.fixture(scope='function')
def db_connection():
    # Eliminar la BBDD anterior si existe para asegurar un estado limpio
    if os.path.exists('database.db'):
        os.remove('database.db')

    # Inicializar una nueva base de datos y obtener una conexión
    init_db()
    conn = connect_db()
    yield conn
    conn.close()


def test_full_referral_commission_chain(db_connection):
    conn = db_connection
    # Crear la cadena de referidos de 3 niveles
    conn.execute("INSERT INTO users (username, email, password) VALUES ('great_granpa', 'gg@test.com', 'pass')")
    great_granpa_id = conn.execute("SELECT id FROM users WHERE username = 'great_granpa'").fetchone()['id']

    conn.execute("INSERT INTO users (username, email, password, referred_by) VALUES ('granpa', 'g@test.com', 'pass', ?)", (great_granpa_id,))
    granpa_id = conn.execute("SELECT id FROM users WHERE username = 'granpa'").fetchone()['id']

    conn.execute("INSERT INTO users (username, email, password, referred_by) VALUES ('parent', 'p@test.com', 'pass', ?)", (granpa_id,))
    parent_id = conn.execute("SELECT id FROM users WHERE username = 'parent'").fetchone()['id']

    conn.execute("INSERT INTO users (username, email, password, referred_by) VALUES ('child', 'c@test.com', 'pass', ?)", (parent_id,))
    child_id = conn.execute("SELECT id FROM users WHERE username = 'child'").fetchone()['id']
    conn.commit()

    # Procesar comisiones para el 'child' que deposita 1000
    process_referral_commissions(child_id, 1000)

    # Verificar comisiones
    parent_balance = conn.execute("SELECT withdrawable_balance FROM users WHERE id = ?", (parent_id,)).fetchone()['withdrawable_balance']
    granpa_balance = conn.execute("SELECT withdrawable_balance FROM users WHERE id = ?", (granpa_id,)).fetchone()['withdrawable_balance']
    great_granpa_balance = conn.execute("SELECT withdrawable_balance FROM users WHERE id = ?", (great_granpa_id,)).fetchone()['withdrawable_balance']

    # Nivel 1 (parent) debe recibir 15% de 1000 = 150
    assert parent_balance == 150

    # Nivel 2 (granpa) debe recibir 2% de 1000 = 20
    assert granpa_balance == 20

    # Nivel 3 (great_granpa) debe recibir 1% de 1000 = 10
    assert great_granpa_balance == 10
