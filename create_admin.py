import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect('database.db')
conn.execute('INSERT INTO users (username, email, password) VALUES (?, ?, ?)',
             ('admin', 'admin@example.com', generate_password_hash('adrian14a')))
conn.commit()
conn.close()
