import sqlite3

def connect_db():
    # Conecta al archivo físico para que los datos sean permanentes
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = connect_db()
    # Tabla de Usuarios: Capital y Balance separados
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            withdrawal_pin TEXT DEFAULT '0000',
            invested_capital REAL DEFAULT 0.0,
            withdrawable_balance REAL DEFAULT 0.0,
            referred_by INTEGER,
            vip_level INTEGER DEFAULT 1,
            date_joined DATETIME DEFAULT CURRENT_TIMESTAMP,
            last_withdrawal_date DATE,
            withdrawal_address_usdt TEXT,
            withdrawal_address_bank TEXT,
            referral_link TEXT
        )
    ''')

    # Tabla de Retiros
    conn.execute('''
        CREATE TABLE IF NOT EXISTS withdrawals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL NOT NULL,
            method TEXT NOT NULL,
            status TEXT DEFAULT 'pendiente',
            request_date DATETIME,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Tabla de Niveles VIP
    conn.execute('''
        CREATE TABLE IF NOT EXISTS vip_levels (
            level INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            cost REAL NOT NULL,
            daily_earning REAL NOT NULL,
            duration_days INTEGER NOT NULL
        )
    ''')

    # Tabla de VIPs de Usuario
    conn.execute('''
        CREATE TABLE IF NOT EXISTS user_vips (
            user_id INTEGER PRIMARY KEY,
            vip_level INTEGER NOT NULL,
            start_date DATE NOT NULL,
            end_date DATE NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (vip_level) REFERENCES vip_levels (level)
        )
    ''')

    # Tabla de Depósitos para revisión de Adriana
    conn.execute('''
        CREATE TABLE IF NOT EXISTS deposits (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            screenshot_path TEXT,
            status TEXT DEFAULT 'pendiente',
            date DATETIME,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')

    # Tabla de Transacciones (Historial)
    conn.execute('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            amount REAL,
            type TEXT,
            status TEXT,
            date DATETIME,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    conn.commit()
    conn.close()
