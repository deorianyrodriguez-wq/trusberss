-- Esquema inicial para la base de datos de la plataforma VIP.

-- Tabla para almacenar los perfiles de los usuarios
CREATE TABLE profiles (
    id UUID PRIMARY KEY REFERENCES auth.users(id),
    username TEXT UNIQUE,
    email TEXT UNIQUE,
    withdrawable_balance NUMERIC(10, 2) DEFAULT 0.00,
    invested_capital NUMERIC(10, 2) DEFAULT 0.00,
    vip_level INTEGER DEFAULT 0,
    referral_code TEXT UNIQUE,
    referred_by UUID REFERENCES profiles(id),
    usdt_wallet TEXT,
    bank_account TEXT,
    is_blocked BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Tabla para definir los niveles VIP
CREATE TABLE vip_levels (
    level INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    cost NUMERIC(10, 2) NOT NULL,
    daily_earning NUMERIC(10, 2) NOT NULL,
    total_earning NUMERIC(10, 2) NOT NULL,
    duration_days INTEGER NOT NULL
);

-- Tabla para registrar transacciones (recargas y retiros)
CREATE TABLE transactions (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES profiles(id),
    type TEXT NOT NULL, -- 'deposit' or 'withdrawal'
    amount NUMERIC(10, 2) NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'approved', 'rejected'
    payment_method TEXT, -- 'usdt', 'bank'
    proof_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now()),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Tabla para registrar las relaciones de referidos
CREATE TABLE referrals (
    id SERIAL PRIMARY KEY,
    referrer_id UUID NOT NULL REFERENCES profiles(id),
    referred_id UUID NOT NULL REFERENCES profiles(id),
    level INTEGER NOT NULL,
    commission_earned NUMERIC(10, 2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Tabla para registrar las ganancias diarias de los usuarios
CREATE TABLE earnings (
    id SERIAL PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES profiles(id),
    amount NUMERIC(10, 2) NOT NULL,
    date DATE NOT NULL,
    collected BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT timezone('utc'::text, now())
);

-- Insertar los datos de los niveles VIP
INSERT INTO vip_levels (level, name, cost, daily_earning, total_earning, duration_days) VALUES
(1, 'VIP 1', 600, 42, 4200, 100),
(2, 'VIP 2', 2000, 140, 14000, 100),
(3, 'VIP 3', 7000, 560, 56000, 100),
(4, 'VIP 4', 10000, 800, 80000, 100),
(5, 'VIP 5', 20000, 1600, 160000, 100),
(6, 'VIP 6', 40000, 3200, 320000, 100),
(7, 'VIP 7', 60000, 5000, 500000, 100);
