import os
from supabase import create_client, Client

# Obtén las credenciales de Supabase de las variables de entorno
url: str = os.environ.get("SUPABASE_URL", "https://xyz.supabase.co")
key: str = os.environ.get("SUPABASE_KEY", "example_key")

# Crea el cliente de Supabase
supabase: Client = create_client(url, key)
