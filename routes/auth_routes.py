from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from core.supabase_client import supabase
import gotrue.errors

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        username = request.form.get('username')
        referrer_code = request.args.get('ref') # Obtener código de referido desde la URL

        try:
            # Crear el usuario en Supabase Auth
            res = supabase.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "username": username
                    }
                }
            })

            # Si el registro es exitoso, ahora creamos el perfil
            user_id = res.user.id

            # Verificar si existe un referido
            referred_by_id = None
            if referrer_code:
                profile_res = supabase.table('profiles').select('id').eq('referral_code', referrer_code).execute()
                if profile_res.data:
                    referred_by_id = profile_res.data[0]['id']

            # Insertar en la tabla 'profiles'
            supabase.table('profiles').insert({
                'id': user_id,
                'username': username,
                'email': email,
                'referral_code': f"{username}{user_id[:4]}", # Generar un código de referido simple
                'referred_by': referred_by_id
            }).execute()

            # Si hay un referido, registrar la relación en la tabla 'referrals'
            if referred_by_id:
                # Nivel 1
                supabase.table('referrals').insert({
                    'referrer_id': referred_by_id,
                    'referred_id': user_id,
                    'level': 1
                }).execute()

                # Nivel 2 y 3
                referrer_l1_res = supabase.table('profiles').select('referred_by').eq('id', referred_by_id).single().execute()
                if referrer_l1_res.data and referrer_l1_res.data['referred_by']:
                    referrer_l2_id = referrer_l1_res.data['referred_by']
                    supabase.table('referrals').insert({
                        'referrer_id': referrer_l2_id,
                        'referred_id': user_id,
                        'level': 2
                    }).execute()

                    referrer_l2_res = supabase.table('profiles').select('referred_by').eq('id', referrer_l2_id).single().execute()
                    if referrer_l2_res.data and referrer_l2_res.data['referred_by']:
                        referrer_l3_id = referrer_l2_res.data['referred_by']
                        supabase.table('referrals').insert({
                            'referrer_id': referrer_l3_id,
                            'referred_id': user_id,
                            'level': 3
                        }).execute()

            flash("✅ Cuenta creada. Por favor, inicia sesión.")
            return redirect(url_for('auth.login'))

        except gotrue.errors.GoTrueApiError as e:
            flash(f"❌ Error en el registro: {e.message}")
        except Exception as e:
            flash(f"❌ Ocurrió un error inesperado: {e}")

    return render_template('auth/register.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')

        # Lógica para el login del administrador
        if email == 'adrian14a' and password == 'admin':
            session['user_role'] = 'admin'
            session['user_id'] = 'admin_user' # ID de sesión para el admin
            return redirect(url_for('admin.panel'))

        try:
            # Iniciar sesión con Supabase
            res = supabase.auth.sign_in_with_password({"email": email, "password": password})

            # Guardar la sesión en Flask
            session['user_id'] = res.user.id
            session['access_token'] = res.session.access_token
            session['user_role'] = 'user' # Por defecto, todos son 'user'

            return redirect(url_for('user.dashboard'))

        except gotrue.errors.GoTrueApiError as e:
            flash(f"❌ Credenciales incorrectas: {e.message}")
        except Exception as e:
            flash(f"❌ Ocurrió un error: {e}")

    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    session.clear()
    # Aunque la sesión de Supabase es stateless (basada en JWT),
    # es una buena práctica llamar a sign_out si se gestionan refresh tokens.
    # supabase.auth.sign_out() # Esto invalidaría el refresh token.
    return redirect(url_for('auth.login'))
