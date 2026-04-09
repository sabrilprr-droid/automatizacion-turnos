import pandas as pd
from pathlib import Path
from datetime import datetime, timedelta
import random

# =====================================================
# CONFIGURACIÓN GENERAL
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
ARCHIVO_EXCEL = BASE_DIR / "data" / "turnos_equipo.xlsx"

print("📂 Archivo Excel:", ARCHIVO_EXCEL)

# =====================================================
# CARGA DE DATOS DESDE EXCEL
# =====================================================

empleados = pd.read_excel(ARCHIVO_EXCEL, sheet_name="empleados")
configuracion = pd.read_excel(ARCHIVO_EXCEL, sheet_name="configuracion")
turnos_definidos = pd.read_excel(ARCHIVO_EXCEL, sheet_name="turnos_definidos")
almuerzo_por_turno = pd.read_excel(ARCHIVO_EXCEL, sheet_name="almuerzo_por_turno")
descansos_planificados = pd.read_excel(ARCHIVO_EXCEL, sheet_name="descansos_planificados")

print("✅ Hojas cargadas correctamente")

# =====================================================
# VALIDACIONES BÁSICAS
# =====================================================

if empleados["id"].duplicated().any():
    raise ValueError("❌ Hay IDs duplicados en la hoja empleados")

empleados_activos = empleados[empleados["activo"] == "SI"]
if empleados_activos.empty:
    raise ValueError("❌ No hay empleados activos")

parametros_necesarios = [
    "horas_semanales",
    "empleados_lun_vie_min",
    "empleados_lun_vie_max",
    "empleados_sabado",
    "empleados_domingo"
]

parametros_excel = configuracion["parametro"].tolist()
for p in parametros_necesarios:
    if p not in parametros_excel:
        raise ValueError(f"❌ Falta el parámetro '{p}' en configuracion")

print("✅ Configuración validada")

if turnos_definidos.empty:
    raise ValueError("❌ No hay turnos definidos")

# =====================================================
# PREPARAR CONFIGURACIÓN
# =====================================================

config = dict(zip(configuracion["parametro"], configuracion["valor"]))
HORAS_SEMANALES = int(config["horas_semanales"])
HORAS_ESPECIALES = [9, 9, 9, 9, 8]  # 44 horas exactas
MAX_EMPLEADOS_8H = 3

print("🧠 Reglas cargadas:")
print(f" - Horas semanales: {HORAS_SEMANALES}")
print(f" - Secuencia semanal: {HORAS_ESPECIALES} (orden aleatorio)")
print(f" - Máximo empleados con 8h por día: {MAX_EMPLEADOS_8H}")

# =====================================================
# DEFINIR SEMANA DE PLANIFICACIÓN
# =====================================================

fecha_inicio = datetime(2026, 3, 18)
fechas_semana = [fecha_inicio + timedelta(days=i) for i in range(7)]

def tipo_dia(fecha):
    dia = fecha.weekday()
    if dia <= 4: return "LV"
    elif dia == 5: return "SAB"
    else: return "DOM"

# =====================================================
# DESCANSOS FORZADOS + FLEXIBLES
# =====================================================

descansos_finales = {}
for emp_id in empleados_activos["id"]:
    dias_forzados = [pd.to_datetime(fila["fecha"]).date()
                     for _, fila in descansos_planificados.iterrows()
                     if fila["id_empleado"] == emp_id]
    faltan = 2 - len(dias_forzados)
    posibles = [f.date() for f in fechas_semana if f.date() not in dias_forzados]
    dias_flexibles = posibles[:faltan] if faltan > 0 else []
    descansos_finales[emp_id] = set(dias_forzados + dias_flexibles)

print("📌 Descansos asignados por empleado:")
for emp_id, dias in descansos_finales.items():
    print(f" - Empleado {emp_id}: {len(dias)} días → {dias}")

# =====================================================
# ASIGNACIÓN DE TURNOS (NUEVA LÓGICA)
# =====================================================

turnos_asignados = {f.date(): [] for f in fechas_semana}
saldo_empleados = {emp_id: 0 for emp_id in empleados_activos["id"]}
dias_trabajados = {emp_id: 0 for emp_id in empleados_activos["id"]}
empleados_8h_por_dia = {f.date(): 0 for f in fechas_semana}

for emp_id in empleados_activos["id"]:
    # Secuencia aleatoria de [9,9,9,9,8]
    horas_plan = HORAS_ESPECIALES.copy()
    random.shuffle(horas_plan)
    dia_index = 0

    for fecha in fechas_semana:
        fecha_date = fecha.date()
        if fecha_date in descansos_finales[emp_id]:
            continue  # día de descanso

        if dia_index >= len(horas_plan):
            break  # ya cumplió los 5 días

        td = tipo_dia(fecha)
        turnos_dia = turnos_definidos[turnos_definidos["tipo_dia"] == td]

        horas_dia_objetivo = horas_plan[dia_index]

        # 🚩 Restricción: el día de 8h solo puede ser lunes–viernes
        if horas_dia_objetivo == 8 and td != "LV":
            horas_dia_objetivo = 9

        # 🚩 Control: máximo 3 empleados con 8h por día
        if horas_dia_objetivo == 8 and empleados_8h_por_dia[fecha_date] >= MAX_EMPLEADOS_8H:
            horas_dia_objetivo = 9

        horas_dia = 0
        asignaciones_dia = []

        for _, turno in turnos_dia.iterrows():
            if saldo_empleados[emp_id] >= HORAS_SEMANALES:
                break
            if horas_dia >= horas_dia_objetivo:
                break

            asignacion = {
                "id_empleado": emp_id,
                "fecha": fecha_date,
                "turno": turno["turno"],
                "horas": float(turno["horas"]),
                "carga": turno["carga"],
                "almuerzo": []
            }

            almuerzos_validos = almuerzo_por_turno[almuerzo_por_turno["turno"] == turno["turno"]]
            if not almuerzos_validos.empty:
                bloques = almuerzos_validos.iloc[0]["bloques_permitidos"]
                asignacion["almuerzo"] = bloques.split(",")

            asignaciones_dia.append(asignacion)
            horas_dia += float(turno["horas"])
            saldo_empleados[emp_id] += float(turno["horas"])

        if horas_dia >= horas_dia_objetivo:
            dias_trabajados[emp_id] += 1
            turnos_asignados[fecha_date].extend(asignaciones_dia)
            if horas_dia_objetivo == 8:
                empleados_8h_por_dia[fecha_date] += 1
            dia_index += 1

# =====================================================
# VALIDACIÓN FINAL
# =====================================================

print("\n📊 RESUMEN FINAL DE HORAS")
for emp_id in empleados_activos["id"]:
    horas_totales = saldo_empleados[emp_id]
    dias_totales = dias_trabajados[emp_id]
    estado_horas = "✅ Cumplió" if horas_totales == HORAS_SEMANALES else f"⚠️ Diferencia de {HORAS_SEMANALES - horas_totales} horas"
    estado_dias = "✅ Cumplió" if dias_totales == len(HORAS_ESPECIALES) else f"⚠️ Diferencia de {len(HORAS_ESPECIALES) - dias_totales} días"
    print(f"Empleado {emp_id}: {horas_totales} horas, {dias_totales} días → {estado_horas}, {estado_dias}")

# =====================================================
# EXPORTAR ARCHIVO FINAL (NOMBRE ÚNICO)
# =====================================================

# Crear carpeta data si no existe
(BASE_DIR / "data").mkdir(exist_ok=True)

timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
nombre_archivo = BASE_DIR / "data" / f"planificacion_{fecha_inicio.date()}_{timestamp}.xlsx"

df_planificacion = pd.DataFrame([
    {
        "fecha": asignacion["fecha"],
        "id_empleado": asignacion["id_empleado"],
        "turno": asignacion["turno"],
        "horas": asignacion["horas"],
        "carga": asignacion["carga"],
        "almuerzos": ",".join(asignacion["almuerzo"])
    }
    for fecha, asignaciones in turnos_asignados.items()
    for asignacion in asignaciones
])

# Exportar a Excel
df_planificacion.to_excel(nombre_archivo, index=False)
print(f"📁 Archivo generado: {nombre_archivo}")
