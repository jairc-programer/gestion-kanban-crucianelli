import hashlib
import bcrypt
import re
from src.database.connection import get_connection

def es_email_valido(email: str) -> bool:
    """Valida que el texto tenga una estructura de correo electrónico válida (ejemplo@dominio.com)."""
    patron = r'^[\w\.-]+@[\w\.-]+\.\w+$'
    return bool(re.match(patron, email.strip().lower()))

def verificar_password(password_plana: str, pass_db: str) -> bool:
    """Verifica la contraseña contra Bcrypt (Supabase) o SHA-256."""
    if not pass_db:
        return False
        
    if pass_db.startswith("$2"):
        try:
            return bcrypt.checkpw(password_plana.encode('utf-8'), pass_db.encode('utf-8'))
        except Exception:
            return False
            
    hash_sha = hashlib.sha256(password_plana.encode('utf-8')).hexdigest()
    return hash_sha == pass_db

def hash_password(password: str) -> str:
    """Genera hash Bcrypt estándar para nuevos usuarios."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def autenticar_usuario(email: str, password: str):
    email_clean = email.strip().lower()
    pass_clean = password.strip()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    is_pg = "psycopg2" in str(type(conn))
    param = "%s" if is_pg else "?"
    
    query = f"SELECT email, password_hash, rol FROM usuarios WHERE LOWER(TRIM(email)) = {param}"
    cursor.execute(query, (email_clean,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        email_db = row["email"]
        pass_db = row["password_hash"]
        rol_db = str(row["rol"])
        
        if verificar_password(pass_clean, pass_db):
            return {"email": email_db, "rol": rol_db}, None
            
    return None, "Correo o contraseña incorrectos."

def registrar_usuario(email: str, password: str, rol_inicial: str | None = None):
    email_clean = email.strip().lower()
    pass_clean = password.strip()
    
    if not es_email_valido(email_clean):
        return False, "Por favor ingrese un correo electrónico válido."
        
    conn = get_connection()
    cursor = conn.cursor()
    
    is_pg = "psycopg2" in str(type(conn))
    param = "%s" if is_pg else "?"
    
    cursor.execute(f"SELECT id FROM usuarios WHERE LOWER(TRIM(email)) = {param}", (email_clean,))
    if cursor.fetchone():
        conn.close()
        return False, "El usuario ya se encuentra registrado. Inicie sesión directamente."
    
    pass_hash = hash_password(pass_clean)
    
    roles_validos = {"PROCESOS", "LOGISTICA", "CONSULTA"}
    if rol_inicial and rol_inicial.strip().upper() in roles_validos:
        rol_asignado = rol_inicial.strip().upper() if is_pg else rol_inicial.strip().capitalize()
    else:
        rol_asignado = "CONSULTA" if is_pg else "Consulta"
    
    try:
        if is_pg:
            query_insert = f"INSERT INTO usuarios (email, password_hash, rol, fecha_creacion) VALUES ({param}, {param}, {param}::rolusuario, CURRENT_TIMESTAMP)"
        else:
            query_insert = f"INSERT INTO usuarios (email, password_hash, rol, fecha_creacion) VALUES ({param}, {param}, {param}, datetime('now'))"
            
        cursor.execute(query_insert, (email_clean, pass_hash, rol_asignado))
        conn.commit()
        conn.close()
        return True, "Usuario registrado exitosamente."
    except Exception as e:
        conn.close()
        return False, f"Error al registrar usuario: {str(e)}"

def actualizar_rol_usuario(email: str, nuevo_rol: str):
    email_clean = email.strip().lower()
    rol_clean = nuevo_rol.strip().upper()
    if rol_clean not in {"PROCESOS", "LOGISTICA", "CONSULTA"}:
        return False, "Rol no válido."

    conn = get_connection()
    cursor = conn.cursor()
    is_pg = "psycopg2" in str(type(conn))
    param = "%s" if is_pg else "?"

    try:
        if is_pg:
            query = f"UPDATE usuarios SET rol = {param}::rolusuario WHERE LOWER(TRIM(email)) = {param}"
        else:
            query = f"UPDATE usuarios SET rol = {param} WHERE LOWER(TRIM(email)) = {param}"
        cursor.execute(query, (rol_clean, email_clean))
        updated = cursor.rowcount
        conn.commit()
        conn.close()
        if updated == 0:
            return False, "No se encontró el usuario en la base de datos."
        return True, f"Rol de {email_clean} actualizado a {rol_clean}."
    except Exception as e:
        conn.close()
        return False, f"Error al actualizar rol: {str(e)}"
