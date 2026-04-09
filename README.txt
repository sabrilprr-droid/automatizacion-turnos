# 📘 Planificación de Turnos de Equipo

Este proyecto automatiza la asignación de turnos semanales para un equipo de empleados, respetando reglas de horas, descansos y restricciones configuradas en un archivo Excel.

---

## 🚀 Flujo General del Código

1. **Configuración inicial**
   - Define rutas base (`BASE_DIR`) y archivo Excel de entrada (`turnos_equipo.xlsx`).
   - Importa librerías: `pandas`, `pathlib`, `datetime`, `random`.

2. **Carga de datos desde Excel**
   - Hojas utilizadas:
     - `empleados`
     - `configuracion`
     - `turnos_definidos`
     - `almuerzo_por_turno`
     - `descansos_planificados`

3. **Validaciones básicas**
   - IDs únicos en empleados.
   - Filtrado de empleados activos.
   - Parámetros críticos presentes en `configuracion`.
   - Turnos definidos disponibles.

4. **Preparación de configuración**
   - Construcción de diccionario `config`.
   - Reglas principales:
     - Horas semanales (`HORAS_SEMANALES`).
     - Secuencia semanal de horas (`HORAS_ESPECIALES`).
     - Máximo de empleados con turnos de 8h por día.

5. **Definición de semana de planificación**
   - Fecha de inicio (`fecha_inicio`).
   - Generación de fechas de la semana.
   - Clasificación de días: **LV** (lunes-viernes), **SAB**, **DOM**.

6. **Asignación de descansos**
   - Combina descansos forzados (Excel) con descansos flexibles.
   - Garantiza 2 días libres por empleado.
   - Resultado en `descansos_finales`.

7. **Asignación de turnos**
   - Para cada empleado activo:
     - Secuencia aleatoria de horas [9,9,9,9,8].
     - Restricciones:
       - 8h solo en lunes-viernes.
       - Máximo 3 empleados con 8h por día.
       - Almuerzos permitidos por turno.
   - Actualiza saldos de horas y días trabajados.

8. **Validación final**
   - Resumen por empleado:
     - Total de horas trabajadas.
     - Total de días cumplidos.
     - Estado de cumplimiento (✅ o ⚠️).

9. **Exportación de resultados**
   - Genera archivo Excel único:
     - `planificacion_<fecha>_<timestamp>.xlsx`
   - Contiene asignaciones de turnos, horas y almuerzos.

---

## 📊 Archivos de Entrada

- **`empleados`** → Lista de empleados con ID y estado (activo/inactivo).
- **`configuracion`** → Parámetros generales de planificación.
- **`turnos_definidos`** → Tipos de turnos disponibles por día.
- **`almuerzo_por_turno`** → Bloques de almuerzo permitidos según turno.
- **`descansos_planificados`** → Días de descanso obligatorios por empleado.

---

## 📂 Archivo de Salida

- **`planificacion_<fecha>_<timestamp>.xlsx`**
  - Contiene:
    - Fecha
    - ID de empleado
    - Turno asignado
    - Horas
    - Carga
    - Almuerzos

---

## 🛠️ Próximos Ajustes Sugeridos

- Balancear carga de horas entre empleados.
- Validar mínimos y máximos de personal por día.
- Reportes más detallados (exceso/déficit de personal).
- Optimización de asignación con algoritmos más avanzados.

---

## 📌 Requisitos

- Python 3.9+
- Librerías:
  - `pandas`
  - `openpyxl`

Instalación rápida:

```bash
pip install pandas openpyxl
