import pandas as pd
from src.database.connection import get_connection

DB_FILE = "TablaZ.xlsx"
SHEET_NAME = "Kanbans CRUCIANELLI"

def subir_excel_a_supabase():
    print("📖 Leyendo archivo Excel TablaZ.xlsx...")
    df = pd.read_excel(DB_FILE, sheet_name=SHEET_NAME)
    
    conn = get_connection()
    cursor = conn.cursor()
    
    registros = []
    print("⏳ Procesando filas...")
    for _, r in df.iterrows():
        # Extraer valores reales evitando nombres de encabezados
        k_code = str(r.get('N° Etiquetas', r.get('N° Etiqueta', ''))).strip().upper()
        if not k_code or k_code in ['NAN', 'NONE', 'N° ETIQUETAS', 'NUMERO_ETIQUETA'] or not k_code.startswith('K'):
            continue
            
        mat = str(r.get('Material', '')).strip().upper()
        if not mat or mat in ['NAN', 'NONE', 'MATERIAL']:
            continue
            
        t_etiq = str(r.get('Tipo Etiqueta', 'KE')).strip()
        t_kanban = str(r.get('Tipo Kanban', 'TARJETA')).strip()
        med = str(r.get('Medio', 'SIN MEDIO DEFINIDO')).strip()
        centro = str(r.get('Centro', 'A110')).strip()
        alm_orig = str(r.get('Almacén Origen', r.get('Almacen Origen', 'L010'))).strip()
        alm_dest = str(r.get('Almacen Destino', r.get('Almacén Destino', 'P140'))).strip()
        p_orig = str(r.get('Puesto trabajo Origen', '-')).strip()
        p_dest = str(r.get('Puesto de trabajo destino', '')).strip().upper()
        
        try: c_repo = float(r.get('Cantidad Reposicion', 0.0))
        except: c_repo = 0.0
        
        un_repo = str(r.get('Unidad Reposicion', 'UN')).strip()
        
        try: c_pp = float(r.get('Cantidad Punto de Pedido', 0.0))
        except: c_pp = 0.0
        
        try: t_dias = int(r.get('Tiempo preparación abast. (en días)', 1))
        except: t_dias = 1
        
        usr_mod = str(r.get('Usuario Modificación', 'Sistema')).strip()
        
        registros.append((
            k_code, t_etiq, t_kanban, med, mat, centro,
            alm_orig, alm_dest, p_orig, p_dest,
            c_repo, un_repo, c_pp, t_dias, usr_mod
        ))

    print(f"🚀 Insertando {len(registros)} registros limpios en Supabase...")
    
    query = """
    INSERT INTO kanbans (
        numero_etiqueta, tipo_etiqueta, tipo_kanban, medio, material, centro,
        almacen_origen, almacen_destino, puesto_origen, puesto_destino,
        cantidad_reposicion, unidad_reposicion, cantidad_punto_pedido,
        tiempo_preparacion_dias, fecha_modificacion, usuario_modificacion
    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), %s)
    ON CONFLICT (numero_etiqueta) DO NOTHING;
    """
    
    cursor.executemany(query, registros)
    conn.commit()
    conn.close()
    print("✅ ¡MIGRACIÓN COMPLETADA CON ÉXITO Y DATOS 100% LIMPIOS!")

if __name__ == "__main__":
    subir_excel_a_supabase()