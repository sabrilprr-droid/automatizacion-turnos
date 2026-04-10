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
almuerzos_definidos = pd.read_excel(ARCHIVO_EXCEL, sheet_name="almuerzos_definidos")
descansos_planificados = pd.read_excel(ARCHIVO_EXCEL, sheet_name="descansos_planificados")
historico_turnos = pd.read_excel(ARCHIVO_EXCEL, sheet_name="historico_turnos")

print("✅ Hojas cargadas correctamente")

# =====================================================
# VALIDACIONES BÁSICAS
# =====================================================

if empleados["id"].duplicated().any():
    raise ValueError("❌ Hay IDs duplicados en la hoja empleados")

empleados_activos = empleados[empleados["activo"] == "SI"]
if empleados_activos.empty:
    raise ValueError("❌ No hay empleados activos")

config = dict(zip(configuracion["parametro"], configuracion["valor"]))
HORAS_SEMANALES = int(config["horas_semanales"])  # 44h trabajo efectivo
MAX_PERSONAS_ALMUERZO = int(config["max_personas_almuerzo"])
MIN_LV = int(config["empleados_lun_vie_min"])
MAX_LV = int(config["empleados_lun_vie_max"])
REQ_SAB = int(config["empleados_sabado"])
REQ_DOM = int(config["empleados_domingo"])

print("🧠 Reglas cargadas:")
print(f" - Horas semanales: {HORAS_SEMANALES}")
print(f" - Máximo personas por bloque almuerzo: {MAX_PERSONAS_ALMUERZO}")
print(f" - Min LV: {MIN_LV}, Max LV: {MAX_LV}, Sab: {REQ_SAB}, Dom: {REQ_DOM}")

# =====================================================
# DEFINIR SEMANA DE PLANIFICACIÓN
# =====================================================

fecha_inicio = datetime(2026, 3, 18)  # tu fecha original
fechas_semana = [fecha_inicio + timedelta(days=i) for i in range(7)]

def tipo_dia(fecha):
    dia = fecha.weekday()
    if dia <= 4: return "LV"
    elif dia == 5: return "SAB"
    else: return "DOM"

# =====================================================
# DESCANSOS FORZADOS + FLEXIBLES (CONSECUTIVOS)
# =====================================================

descansos_finales = {}
for emp_id in empleados_activos["id"]:
    dias_forzados = [pd.to_datetime(fila["fecha"]).date()
                     for _, fila in descansos_planificados.iterrows()
                     if fila["id_empleado"] == emp_id]
    faltan = 2 - len(dias_forzados)
    posibles = [f.date() for f in fechas_semana if f.date() not in dias_forzados]

    dias_flexibles = []
    for i in range(len(posibles)-1):
        if posibles[i+1] == posibles[i] + timedelta(days=1):
            dias_flexibles = [posibles[i], posibles[i+1]]
            break
    if not dias_flexibles and faltan > 0:
        dias_flexibles = posibles[:faltan]
    descansos_finales[emp_id] = set(dias_forzados + dias_flexibles)

print("📌 Descansos asignados por empleado:")
for emp_id, dias in descansos_finales.items():
    print(f" - Empleado {emp_id}: {len(dias)} días → {dias}")

# =====================================================
# ASIGNACIÓN DE TURNOS Y ALMUERZOS
# =====================================================

turnos_asignados = []
saldo_empleados = {emp_id: 0 for emp_id in empleados_activos["id"]}
almuerzos_por_bloque = {f.date(): {bloque: 0 for bloque in almuerzos_definidos["bloque"]} for f in fechas_semana}

for emp_id in empleados_activos["id"]:
    bloque_turno = turnos_definidos[turnos_definidos["tipo_dia"] == "LV"].sample(1).iloc[0]["turno"]
    bloque_almuerzo = random.choice(almuerzos_definidos["bloque"].tolist())

    dias_trabajo = [f.date() for f in fechas_semana if f.date() not in descansos_finales[emp_id]]
    if len(dias_trabajo) < 5: continue
    dia_reducido = random.choice(dias_trabajo[:5])

    for fecha in fechas_semana:
        fecha_date = fecha.date()
        if fecha_date in descansos_finales[emp_id]:
            asignacion = {
                "fecha": fecha_date,
                "id_empleado": emp_id,
                "turno": "",
                "horas_trabajo": "",
                "almuerzo": "",
                "horas_total": "",
                "carga": ""
            }
        else:
            td = tipo_dia(fecha)
            turno = turnos_definidos[(turnos_definidos["tipo_dia"] == td) & (turnos_definidos["turno"] == bloque_turno)]
            if turno.empty:
                turno = turnos_definidos[turnos_definidos["tipo_dia"] == td].sample(1)
            turno = turno.iloc[0]

            if fecha_date == dia_reducido and td == "LV":
                horas_trabajo = 8
                horas_total = 9
            else:
                horas_trabajo = turno["horas_trabajo"]
                horas_total = turno["horas_total"]

            if almuerzos_por_bloque[fecha_date][bloque_almuerzo] >= MAX_PERSONAS_ALMUERZO:
                disponibles = [b for b in almuerzos_definidos["bloque"] if almuerzos_por_bloque[fecha_date][b] < MAX_PERSONAS_ALMUERZO]
                bloque_almuerzo_final = random.choice(disponibles) if disponibles else bloque_almuerzo
            else:
                bloque_almuerzo_final = bloque_almuerzo

            almuerzos_por_bloque[fecha_date][bloque_almuerzo_final] += 1

            asignacion = {
                "fecha": fecha_date,
                "id_empleado": emp_id,
                "turno": turno["turno"],
                "horas_trabajo": horas_trabajo,
                "almuerzo": bloque_almuerzo_final,
                "horas_total": horas_total,
                "carga": turno["carga"]
            }
            saldo_empleados[emp_id] += horas_trabajo

        turnos_asignados.append(asignacion)

# =====================================================
# EXPORTAR ARCHIVO FINAL + HISTÓRICO
# =====================================================

(BASE_DIR / "data").mkdir(exist_ok=True)
timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
nombre_archivo = BASE_DIR / "data" / f"planificacion_{fecha_inicio.date()}_{timestamp}.xlsx"

df_planificacion = pd.DataFrame(turnos_asignados)
df_planificacion.to_excel(nombre_archivo, index=False)
print(f"📁 Archivo generado: {nombre_archivo}")

df_historico = pd.concat([historico_turnos, df_planificacion], ignore_index=True)
historico_archivo = BASE_DIR / "data" / "turnos_equipo_actualizado.xlsx"

with pd.ExcelWriter(historico_archivo, engine="openpyxl", mode="w") as writer:
    empleados.to_excel(writer, sheet_name="empleados", index=False)
    configuracion.to_excel(writer, sheet_name="configuracion", index=False)
    turnos_definidos.to_excel(writer, sheet_name="turnos_definidos", index=False)
    almuerzo_por_turno.to_excel(writer, sheet_name="almuerzo_por_turno", index=False)
    almuerzos_definidos.to_excel(writer, sheet_name="almuerzos_definidos", index=False)
    descansos_planificados.to_excel(writer, sheet_name="descansos_planificados", index=False)
    df_historico.to_excel(writer, sheet_name="historico_turnos", index=False)

print(f"📁 Histórico actualizado en: {historico_archivo}")
