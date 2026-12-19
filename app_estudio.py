import re
import json
import time
import requests
from datetime import datetime, date, timedelta, time as dt_time
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from html import escape as html_escape
from google.oauth2 import service_account
from google.auth.transport.requests import AuthorizedSession
from requests.exceptions import RequestException

# ------------------ TIMEZONE HELPERS ------------------
try:
    from zoneinfo import ZoneInfo
    _HAS_ZONEINFO = True
except Exception:
    ZoneInfo = None
    _HAS_ZONEINFO = False
    try:
        import pytz
    except Exception:
        pytz = None

def cargar_estilos(color_principal="#00e676", color_principal_rgba="rgba(0, 230, 118, 0.2)"):
    st.markdown(f"""
        <style>
        /* Forzar modo oscuro permanente */
        .stApp {{
            background-color: #0e1117 !important;
            color: #ffffff !important;
        }}

        div[data-testid="stMainBlockContainer"],
        div[data-testid="stAppViewBlockContainer"],
        .block-container {{
            padding-top: 3rem !important;
        }}

        .st-key-selector_materia_rapido {{
            --primary-color: {color_principal} !important;
            --st-primary-color: {color_principal} !important;
            accent-color: {color_principal} !important;
        }}
        div[data-testid="stSlider"] .react-aria-SliderThumb,
        div[data-testid="stSlider"] [class*="e23vpic3"] {{
            background-color: {color_principal} !important;
            border-color: {color_principal} !important;
            width: 24px !important;
            height: 24px !important;
        }}
        div[data-testid="stSliderThumbValue"] {{
            color: {color_principal} !important;
        }}

        html, body, [class*="css"] {{ font-size: 18px !important; }}
        h1 {{ font-size: 2.5rem !important; }}
        h2 {{ font-size: 2rem !important; }}
        h3 {{ font-size: 1.5rem !important; }}

        /* Estilo de la tarjeta */
        .materia-card {{
            background-color: #262730;
            border: 1px solid #464b5c;
            padding: 20px;
            border-radius: 15px;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.3);
        }}
        .materia-title {{ font-size: 1.4rem; font-weight: bold; color: #ffffff; margin-bottom: 5px; }}
        
        /* EL TIEMPO */
        .materia-time {{ 
            font-size: 1.6rem; 
            font-weight: bold; 
            color: {color_principal}; 
            font-family: 'Courier New', monospace; 
            margin-bottom: 15px; 
        }}

        .status-badge {{ display: inline-block; padding: 5px 10px; border-radius: 12px; font-size: 0.9rem; font-weight: bold; margin-bottom: 10px; }}
        .status-active {{ background-color: {color_principal_rgba}; color: {color_principal}; border: 1px solid {color_principal}; }}

        div.stButton > button {{ font-size: 1.2rem !important; font-weight: bold !important; border-radius: 12px !important; }}
        .btn-grande div[data-testid="stButton"] button {{ height: 3.5rem !important; }}

        div[data-testid="stColumns"] {{ align-items: flex-start !important; }}

        /* ESTILO DEL HEATMAP (GITHUB) */
        .heatmap-cell {{
            transition: filter 0.15s ease;
        }}
        .heatmap-cell:hover {{
            filter: brightness(1.3);
            cursor: pointer;
        }}

        @keyframes progressBarLightSweep {{
            0% {{ transform: translateX(-160%) skewX(-20deg); opacity: 0; }}
            12% {{ transform: translateX(-160%) skewX(-20deg); opacity: 0; }}
            20% {{ transform: translateX(-80%) skewX(-20deg); opacity: 0.6; }}
            78% {{ transform: translateX(420%) skewX(-20deg); opacity: 0.6; }}
            90%, 100% {{ transform: translateX(650%) skewX(-20deg); opacity: 0; }}
        }}
        .progress-light-sweep {{
            position: relative;
            overflow: hidden;
            isolation: isolate;
        }}
        .progress-light-sweep::after {{
            content: "";
            position: absolute;
            top: -55%;
            bottom: -55%;
            left: -28%;
            width: 24%;
            border-radius: inherit;
            background: linear-gradient(
                100deg,
                transparent 15%,
                rgba(255, 255, 255, 0.95) 50%,
                transparent 85%
            );
            transform: translateX(-160%) skewX(-20deg);
            opacity: 0;
            animation: progressBarLightSweep 5.4s linear infinite;
            pointer-events: none;
            z-index: 2;
        }}
        @media (prefers-reduced-motion: reduce) {{
            .progress-light-sweep::after {{
                animation: none !important;
            }}
        }}

        .record-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-top: 14px;
        }}
        .record-card {{
            min-width: 0;
            padding: 12px 14px;
            border: 1px solid #343942;
            border-radius: 10px;
            background: linear-gradient(145deg, #24262d, #1b1c21);
        }}
        .record-label {{ color: #969ba5; font-size: 0.76rem; letter-spacing: 0.06em; text-transform: uppercase; }}
        .record-value {{ margin-top: 4px; color: #fff; font-size: 1.3rem; font-weight: 700; line-height: 1.2; font-variant-numeric: tabular-nums; }}
        .record-detail {{ margin-top: 4px; color: #858a94; font-size: 0.78rem; }}
        @media (max-width: 520px) {{
            .record-grid {{ gap: 7px; }}
            .record-card {{ padding: 10px; }}
            .record-value {{ font-size: 1.12rem; }}
            .record-label, .record-detail {{ font-size: 0.7rem; }}
        }}
        </style>
    """, unsafe_allow_html=True)

def generar_particulas(color):
    return """
    <style>
    .particles-container {
        position: fixed;
        top: 0;
        left: 0;
        width: 100vw;
        height: 100vh;
        pointer-events: none;
        z-index: 0;
        overflow: hidden;
    }
    .particle {
        position: absolute;
        bottom: -20px;
        width: 6px;
        height: 6px;
        background-color: COLOR_PARTICULA;
        border-radius: 50%;
        box-shadow: 0 0 10px COLOR_PARTICULA, 0 0 20px COLOR_PARTICULA;
        animation: floatUp 5s infinite ease-in;
        opacity: 0;
    }
    @keyframes floatUp {
        0% { transform: translateY(0) scale(1); opacity: 1; }
        100% { transform: translateY(-100vh) scale(0.5); opacity: 0; }
    }
    .particle:nth-child(1) { left: 15%; animation-duration: 6s; animation-delay: 0s; }
    .particle:nth-child(2) { left: 35%; animation-duration: 5s; animation-delay: 2s; }
    .particle:nth-child(3) { left: 55%; animation-duration: 7s; animation-delay: 1s; }
    .particle:nth-child(4) { left: 75%; animation-duration: 4.5s; animation-delay: 3s; }
    .particle:nth-child(5) { left: 85%; animation-duration: 8s; animation-delay: 0.5s; }
    .particle:nth-child(6) { left: 25%; animation-duration: 5.5s; animation-delay: 1.5s; }
    .particle:nth-child(7) { left: 65%; animation-duration: 6.5s; animation-delay: 2.5s; }
    </style>
    <div class="particles-container">
        <div class="particle"></div><div class="particle"></div>
        <div class="particle"></div><div class="particle"></div>
        <div class="particle"></div><div class="particle"></div>
        <div class="particle"></div>
    </div>
    """.replace("COLOR_PARTICULA", color)

def _argentina_now_global():
    if ZoneInfo is not None:
        return datetime.now(ZoneInfo('America/Argentina/Cordoba'))
    if 'pytz' in globals() and pytz is not None:
        return datetime.now(pytz.timezone('America/Argentina/Cordoba'))
    return datetime.now()

def ahora_str():
    dt = _argentina_now_global()
    try:
        return dt.isoformat(sep=" ", timespec="seconds")
    except:
        return dt.strftime("%Y-%m-%d %H:%M:%S")

def parse_datetime(s):
    if not s or str(s).strip() == "":
        raise ValueError("Marca vacía")
    s = str(s).strip()
    TZ = _argentina_now_global().tzinfo
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            return dt.replace(tzinfo=TZ)
        return dt.astimezone(TZ)
    except:
        pass
    fmts = ["%Y-%m-%d %H:%M:%S%z", "%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%d %H:%M:%S"]
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                return dt.replace(tzinfo=TZ)
            return dt.astimezone(TZ)
        except:
            continue
    raise ValueError(f"Formato inválido: {s}")

def parse_sheet_date(s, default_year=None):
    if not s or str(s).strip() == "":
        return None
    s = str(s).strip()
    if default_year is None:
        default_year = _argentina_now_global().year

    fmts = [
        "%d/%m/%Y", "%d/%m/%y",
        "%Y-%m-%d", "%Y/%m/%d",
        "%d-%m-%Y", "%d-%m-%y",
        "%d/%m", "%d-%m"
    ]
    for fmt in fmts:
        try:
            dt = datetime.strptime(s, fmt)
            if "%Y" not in fmt and "%y" not in fmt:
                dt = dt.replace(year=default_year)
            return dt.date()
        except ValueError:
            continue
    return None

def hms_a_segundos(hms):
    if not hms: return 0
    try:
        h, m, s = map(int, hms.split(":"))
        return h*3600 + m*60 + s
    except:
        return 0

def segundos_a_hms(seg):
    h = seg // 3600
    m = (seg % 3600) // 60
    s = seg % 60
    return f"{h:02d}:{m:02d}:{s:02d}"

def parse_float_or_zero(s):
    if s is None: return 0.0
    try: return float(str(s).replace(",", ".").strip())
    except: return 0.0

def parse_time_cell_to_seconds(val):
    if val is None: return 0
    s = str(val).strip()
    if s == "": return 0
    if ":" in s:
        try: return hms_a_segundos(s)
        except: return 0
    try:
        f = float(s.replace(",", "."))
        if 0 <= f <= 1:
            return int(f * 86400)
        return int(f)
    except:
        return 0


def parse_historial_study_seconds(value):
    """Lee la columna G como duración o como horas decimales."""
    if value is None or str(value).strip() == "":
        return 0
    raw = str(value).strip()
    if ":" in raw:
        return parse_time_cell_to_seconds(raw)
    return max(0, int(round(parse_float_or_zero(raw) * 3600)))


def calcular_records_estudio(historial_diario, fecha_actual, segundos_hoy=0):
    """Calcula los récords del año en curso."""
    inicio_anio = date(fecha_actual.year, 1, 1)
    dias = {
        fecha: max(0, int(segundos))
        for fecha, segundos in (historial_diario or {}).items()
        if inicio_anio <= fecha <= fecha_actual
    }
    dias[fecha_actual] = max(dias.get(fecha_actual, 0), int(segundos_hoy or 0))

    record_diario = max(
        ((fecha, segundos) for fecha, segundos in dias.items() if segundos > 0),
        key=lambda item: item[1],
        default=(None, 0),
    )

    mejor_racha = 0
    mejor_inicio = None
    mejor_fin = None
    racha_actual = 0
    inicio_actual = None
    fecha_anterior = None
    for fecha in sorted(dias):
        if dias[fecha] > 0:
            if fecha_anterior == fecha - timedelta(days=1):
                racha_actual += 1
            else:
                racha_actual = 1
                inicio_actual = fecha
            if racha_actual > mejor_racha:
                mejor_racha = racha_actual
                mejor_inicio = inicio_actual
                mejor_fin = fecha
            fecha_anterior = fecha
        else:
            racha_actual = 0
            inicio_actual = None
            fecha_anterior = None

    return {
        "racha_dias": mejor_racha,
        "racha_inicio": mejor_inicio,
        "racha_fin": mejor_fin,
        "diario_segundos": record_diario[1],
        "diario_fecha": record_diario[0],
    }

def sanitize_key(s):
    return re.sub(r'[^a-zA-Z0-9_]', '_', s)

def pedir_rerun():
    st.session_state["_do_rerun"] = True

# ------------------ GOOGLE SHEETS SESSION ------------------
@st.cache_resource
def get_sheets_session():
    try:
        key_dict = json.loads(st.secrets["service_account"])
    except Exception:
        st.error(f"Error leyendo st.secrets['service_account']")
        st.stop()
    try:
        creds = service_account.Credentials.from_service_account_info(
            key_dict,
            scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        return AuthorizedSession(creds)
    except Exception:
        st.error(f"Error creando credenciales")
        st.stop()

session = get_sheets_session()

def sheets_batch_get(spreadsheet_id, ranges, value_render_option="FORMATTED_VALUE"):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values:batchGet"
    unique_ranges = list(dict.fromkeys(ranges))
    params = []
    for r in unique_ranges:
        params.append(("ranges", r))
    params.append(("valueRenderOption", value_render_option))
    try:
        resp = session.get(url, params=params, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        ordered_results = data.get("valueRanges", [])
        result_map = {r: res for r, res in zip(unique_ranges, ordered_results)}
        return {"valueRanges": [result_map.get(r, {}) for r in ranges]}
    except RequestException as e:
        raise RuntimeError(f"Error HTTP en batchGet: {e}")

def sheets_batch_update(spreadsheet_id, updates):
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}/values:batchUpdate"
    data = {
        "valueInputOption": "USER_ENTERED",
        "data": [{"range": r, "values": [[v]]} for r, v in updates]
    }
    try:
        resp = session.post(url, json=data, timeout=30)
        resp.raise_for_status()
        return resp.json()
    except RequestException as e:
        raise RuntimeError(f"Error HTTP en batchUpdate: {e}")

# ------------------ CONSTANTES ESTRUCTURALES ------------------
FECHA_BASE = date(2026, 1, 1)
SHEET_FACUNDO = "F. Materias"
SHEET_IVAN = "I. Materias"
SHEET_MARCAS = "marcas"
FACUNDO_ESTADO_POR_COLUMNA = {
    "B": "Z10", "C": "Z14", "D": "Z4", "E": "Z5", "F": "Z6",
}
IVAN_ESTADO_POR_COLUMNA = {
    "B": "Z8", "C": "Z9", "D": "Z13", "E": "Z11", "F": "Z12",
}
ESTADOS_FACUNDO = tuple(
    f"'{SHEET_MARCAS}'!{celda}"
    for celda in ("Z10", "Z14", "Z4", "Z5", "Z6", "Z16", "Z17", "Z18")
)
ESTADOS_IVAN = tuple(
    f"'{SHEET_MARCAS}'!{celda}"
    for celda in ("Z8", "Z9", "Z13", "Z11", "Z12")
)


@st.cache_data(ttl=30)
def _cargar_grilla_materias(spreadsheet_id, sheet_name, end_column):
    metadata_url = f"https://sheets.googleapis.com/v4/spreadsheets/{spreadsheet_id}"
    response = session.get(
        metadata_url,
        params={"fields": "sheets(properties(title,gridProperties(rowCount)))"},
        timeout=30,
    )
    response.raise_for_status()
    sheets = response.json().get("sheets", [])
    row_count = next(
        (
            int(item.get("properties", {}).get("gridProperties", {}).get("rowCount", 0))
            for item in sheets
            if item.get("properties", {}).get("title") == sheet_name
        ),
        0,
    )
    if row_count < 1:
        raise ValueError(f"No se encontró la pestaña {sheet_name!r} o no tiene filas.")
    rango = f"'{sheet_name}'!A1:{end_column}{row_count}"
    result = sheets_batch_get(
        spreadsheet_id, [rango], value_render_option="UNFORMATTED_VALUE"
    )
    value_ranges = result.get("valueRanges", [])
    return value_ranges[0].get("values", []) if value_ranges else []


def _valor_fila(row, index):
    return row[index] if index < len(row) else ""


def _fecha_hoja(value):
    if isinstance(value, (int, float)):
        return date(1899, 12, 30) + timedelta(days=round(float(value)))
    return parse_sheet_date(value)


def _resolver_fecha_y_encabezado(rows, target_date, sheet_name):
    indice_fecha = next(
        (
            index for index, row in enumerate(rows)
            if _fecha_hoja(_valor_fila(row, 0)) == target_date
        ),
        None,
    )
    if indice_fecha is None:
        raise ValueError(f"No hay una fila con {target_date:%d/%m/%Y} en {sheet_name}.")
    indice_encabezado = next(
        (
            index for index in range(indice_fecha - 1, -1, -1)
            if _fecha_hoja(_valor_fila(rows[index], 0)) is None
            and any(
                isinstance(_valor_fila(rows[index], col), str)
                and _valor_fila(rows[index], col).strip()
                for col in range(1, 6)
            )
        ),
        None,
    )
    if indice_encabezado is None:
        raise ValueError(f"No encontré encabezados antes de {target_date:%d/%m/%Y} en {sheet_name}.")
    return indice_fecha, indice_encabezado


def _categoria_celda(nombre, letra, usuario="Facundo"):
    clave = str(nombre or "").strip().casefold()
    if not clave:
        return None
    if clave in {"trabajo", "personal"}:
        return {"categoria": "Trabajo", "estado": "Z16", "excluir": True}
    if clave == "papá":
        return {"categoria": "Trabajo", "estado": "Z17", "excluir": True}
    if clave == "extracurricular":
        return {"categoria": "Extracurricular", "estado": "Z18", "excluir": True}
    if clave in {"estudio", "total"}:
        return None
    estado_por_columna = (
        IVAN_ESTADO_POR_COLUMNA
        if usuario == "Iván"
        else FACUNDO_ESTADO_POR_COLUMNA
    )
    estado = estado_por_columna.get(letra)
    return {"categoria": "Estudio", "estado": estado, "excluir": False}


def _configurar_usuario_facundo(target_date, rows=None):
    rows = rows if rows is not None else _cargar_grilla_materias(
        st.secrets["sheet_id"], SHEET_FACUNDO, "J"
    )
    indice_fecha, indice_header = _resolver_fecha_y_encabezado(
        rows, target_date, SHEET_FACUNDO
    )
    row_number = indice_fecha + 1
    header = rows[indice_header]
    materias = {}
    for index, letra in enumerate(("B", "C", "D", "E", "F"), start=1):
        nombre = str(_valor_fila(header, index) or "").strip()
        detalle = _categoria_celda(nombre, letra)
        if not nombre or not detalle or not detalle["estado"]:
            continue
        materias[nombre] = {
            "time": f"'{SHEET_FACUNDO}'!{letra}{row_number}",
            "est": f"'{SHEET_MARCAS}'!{detalle['estado']}",
            **{key: value for key, value in detalle.items() if key != "estado"},
        }
    for index, letra in ((7, "H"), (8, "I")):
        nombre = str(_valor_fila(header, index) or "").strip()
        detalle = _categoria_celda(nombre, letra)
        if not nombre or not detalle or not detalle["estado"] or detalle["categoria"] == "Estudio":
            continue
        materias[nombre] = {
            "time": f"'{SHEET_FACUNDO}'!{letra}{row_number}",
            "est": f"'{SHEET_MARCAS}'!{detalle['estado']}",
            **{key: value for key, value in detalle.items() if key != "estado"},
        }
    return row_number, materias


def _configurar_usuario_ivan(target_date, rows=None):
    rows = rows if rows is not None else _cargar_grilla_materias(
        st.secrets["sheet_id"], SHEET_IVAN, "G"
    )
    try:
        indice_fecha, indice_header = _resolver_fecha_y_encabezado(
            rows, target_date, SHEET_IVAN
        )
    except ValueError as error:
        if "No hay una fila con" in str(error):
            return None, {}
        raise
    row_number = indice_fecha + 1
    header = rows[indice_header]
    materias = {}
    for index, letra in enumerate(("B", "C", "D", "E", "F"), start=1):
        nombre = str(_valor_fila(header, index) or "").strip()
        detalle = _categoria_celda(nombre, letra, usuario="Iván")
        if not nombre or not detalle or detalle["categoria"] != "Estudio" or not detalle["estado"]:
            continue
        materias[nombre] = {
            "time": f"'{SHEET_IVAN}'!{letra}{row_number}",
            "est": f"'{SHEET_MARCAS}'!{detalle['estado']}",
            "categoria": "Estudio",
        }
    return row_number, materias

# CELDAS UNICAS Y FIJAS PARA EL OBJETIVO DE CADA UNO (EN MINUTOS)
RANGO_OBJ_IVAN = f"'{SHEET_MARCAS}'!O2"
RANGO_OBJ_FACU = f"'{SHEET_MARCAS}'!P2"

# ------------------ CONFIGURACIÓN DINÁMICA DEL DÍA ------------------
def get_day_config(target_date=None):
    if target_date is None:
        target_date = _argentina_now_global().date()
    time_row2, materias_facundo = _configurar_usuario_facundo(target_date)
    time_row, materias_ivan = _configurar_usuario_ivan(target_date)
    users_dict = {
        "Facundo": materias_facundo,
        "Iván": materias_ivan,
    }
    
    return {
        "TIME_ROW": time_row,
        "TIME_ROW_FACUNDO": time_row2,
        "USERS": users_dict,
    }

# ------------------ CARGA UNIFICADA DE DATOS ------------------
@st.cache_data(ttl=30)
def cargar_datos_unificados(fecha_str):
    target_date = datetime.strptime(fecha_str, "%Y-%m-%d").date()
    cfg = get_day_config(target_date)
    USERS_LOCAL = cfg["USERS"]
    filas_facu = _cargar_grilla_materias(
        st.secrets["sheet_id"], SHEET_FACUNDO, "J"
    )
    filas_ivan = _cargar_grilla_materias(
        st.secrets["sheet_id"], SHEET_IVAN, "G"
    )
    
    all_ranges = []
    mapa_indices = {
        "materias": {},
        "objs": {},
        "tiempos_ultimos_7_dias": {},
    }
    idx = 0
    
    for user, materias in USERS_LOCAL.items():
        for m, info in materias.items():
            all_ranges.append(info["est"]); mapa_indices["materias"][(user, m, "est")] = idx; idx += 1
            all_ranges.append(info["time"]); mapa_indices["materias"][(user, m, "time")] = idx; idx += 1

    all_ranges.append(RANGO_OBJ_FACU); mapa_indices["objs"]["Facundo"] = idx; idx += 1
    all_ranges.append(RANGO_OBJ_IVAN); mapa_indices["objs"]["Iván"] = idx; idx += 1

    inicio_anio = date(target_date.year, 1, 1)
    fechas_ultimos_7_dias = [
        target_date - timedelta(days=desfase)
        for desfase in range(6, -1, -1)
        if target_date - timedelta(days=desfase) >= max(FECHA_BASE, inicio_anio)
    ]
    for fecha in fechas_ultimos_7_dias:
        cfg_fecha = get_day_config(fecha)
        for usuario, materias in cfg_fecha["USERS"].items():
            for materia, info in materias.items():
                mapa_indices["tiempos_ultimos_7_dias"].setdefault(
                    usuario, {}
                ).setdefault(materia, [])
                all_ranges.append(info["time"])
                mapa_indices["tiempos_ultimos_7_dias"][usuario][materia].append(idx)
                idx += 1

    try:
        res = sheets_batch_get(st.secrets["sheet_id"], all_ranges)
    except Exception as e:
        st.error(f"Error API Google Sheets: {e}")
        st.stop()

    values = res.get("valueRanges", [])
    
    def get_val(i, default=""):
        if i >= len(values): return default
        vr = values[i]; rows = vr.get("values", [])
        if not rows: return default
        return rows[0][0] if rows[0] else default

    def construir_historial(rows, es_facundo):
        historial_estudio = {}
        historial_trabajo = {}
        historial_extra = {}
        header = None
        for row in rows:
            fecha = _fecha_hoja(_valor_fila(row, 0))
            if fecha is None:
                if any(str(_valor_fila(row, col)).strip() for col in range(1, 6)):
                    header = row
                continue
            if fecha > target_date or header is None:
                continue

            segundos_estudio = 0
            for col_index in range(1, 6):
                nombre = str(_valor_fila(header, col_index) or "").strip()
                categoria = _categoria_celda(
                    nombre,
                    "BCDEF"[col_index - 1],
                    usuario="Facundo" if es_facundo else "Iván",
                )
                if categoria and categoria["categoria"] == "Estudio":
                    segundos_estudio += parse_time_cell_to_seconds(
                        _valor_fila(row, col_index)
                    )

            segundos_trabajo = 0
            segundos_extra = 0
            if es_facundo:
                for col_index, letra in ((7, "H"), (8, "I")):
                    nombre = str(_valor_fila(header, col_index) or "").strip()
                    categoria = _categoria_celda(nombre, letra)
                    segundos = parse_time_cell_to_seconds(
                        _valor_fila(row, col_index)
                    )
                    if categoria and categoria["categoria"] == "Trabajo":
                        segundos_trabajo += segundos
                    elif categoria and categoria["categoria"] == "Extracurricular":
                        segundos_extra += segundos

            historial_estudio[fecha] = segundos_estudio
            historial_trabajo[fecha] = segundos_trabajo
            historial_extra[fecha] = segundos_extra

        inicio = target_date - timedelta(days=29)
        inicio_anio = date(target_date.year, 1, 1)
        fechas_30_dias = [
            inicio + timedelta(days=offset) for offset in range(30)
        ]
        horas_estudio = [
            historial_estudio.get(fecha, 0) / 3600 if fecha >= inicio_anio else 0
            for fecha in fechas_30_dias
        ]
        horas_trabajo = [
            historial_trabajo.get(fecha, 0) / 3600 if fecha >= inicio_anio else 0
            for fecha in fechas_30_dias
        ]
        horas_extra = [
            historial_extra.get(fecha, 0) / 3600 if fecha >= inicio_anio else 0
            for fecha in fechas_30_dias
        ]
        return historial_estudio, historial_trabajo, historial_extra, horas_estudio, horas_trabajo, horas_extra

    data_usuarios = {u: {"estado": {}, "tiempos": {}} for u in USERS_LOCAL}
    materia_en_curso = None
    inicio_dt = None

    for user, materias in USERS_LOCAL.items():
        for m in materias:
            idx_est = mapa_indices["materias"][(user, m, "est")]
            raw_est = get_val(idx_est)
            data_usuarios[user]["estado"][m] = raw_est

            idx_time = mapa_indices["materias"][(user, m, "time")]
            raw_time = get_val(idx_time)
            secs = parse_time_cell_to_seconds(raw_time)
            data_usuarios[user]["tiempos"][m] = segundos_a_hms(secs)

            if user == st.session_state.get("usuario_seleccionado") and str(raw_est).strip() != "":
                try:
                    inicio_dt = parse_datetime(raw_est)
                    materia_en_curso = m
                except Exception:
                    pass

    objs = {
        "Facundo": parse_float_or_zero(get_val(mapa_indices["objs"]["Facundo"])),
        "Iván": parse_float_or_zero(get_val(mapa_indices["objs"]["Iván"]))
    }

    tiempos_ultimos_7_dias = {}
    for usuario, materias in mapa_indices["tiempos_ultimos_7_dias"].items():
        tiempos_ultimos_7_dias[usuario] = {}
        for materia, indices in materias.items():
            total_materia = sum(
                parse_time_cell_to_seconds(get_val(indice))
                for indice in indices
            )
            tiempos_ultimos_7_dias[usuario][materia] = total_materia

    (
        historial_diario_facu,
        historial_trabajo_facu,
        historial_extra_facu,
        hist_facu_vals,
        hist_trabajo_facu_vals,
        hist_extra_facu_vals,
    ) = construir_historial(filas_facu, True)
    (
        historial_diario_ivan,
        _,
        _,
        hist_ivan_vals,
        _,
        _,
    ) = construir_historial(filas_ivan, False)

    if "usuario_seleccionado" in st.session_state:
        st.session_state["materia_activa"] = materia_en_curso
        st.session_state["inicio_dt"] = inicio_dt

    return {
        "users_data": data_usuarios,
        "objs": objs,
        "hist_facu": hist_facu_vals,
        "hist_ivan": hist_ivan_vals,
        "hist_trabajo_facu": hist_trabajo_facu_vals,
        "hist_extracurricular_facu": hist_extra_facu_vals,
        "historial_diario_facu": historial_diario_facu,
        "historial_diario_ivan": historial_diario_ivan,
        "historial_trabajo_facu": historial_trabajo_facu,
        "historial_extracurricular_facu": historial_extra_facu,
        "tiempos_ultimos_7_dias": tiempos_ultimos_7_dias,
    }

def batch_write(updates):
    try:
        sheets_batch_update(st.secrets["sheet_id"], updates)
        cargar_datos_unificados.clear()
    except Exception as e:
        st.error(f"Error escribiendo Google Sheets: {e}")
        st.stop()

# ------------------ CALLBACKS ------------------
def start_materia_callback(usuario, materia):
    try:
        cfg = get_day_config()
        info = cfg["USERS"][usuario][materia]
        
        now_str = ahora_str()
        estados_conocidos = ESTADOS_FACUNDO if usuario == "Facundo" else ESTADOS_IVAN
        rangos_estado = tuple(dict.fromkeys(
            [m_datos["est"] for m_datos in cfg["USERS"][usuario].values()]
            + list(estados_conocidos)
        ))
        updates = [
            (rango, now_str if rango == info["est"] else "")
            for rango in rangos_estado
        ]
        batch_write(updates)
        st.session_state["materia_activa"] = materia
        st.session_state["inicio_dt"] = parse_datetime(now_str)
        st.session_state["selector_materia_rapido"] = materia
    except Exception as e:
        st.error(f"start_materia error: {e}")
    finally:
        pedir_rerun()

def stop_materia_callback(usuario, materia):
    try:
        cfg = get_day_config()
        info = cfg["USERS"][usuario][materia]
        
        inicio = st.session_state.get("inicio_dt")
        if inicio is None or st.session_state.get("materia_activa") != materia:
            try:
                res = sheets_batch_get(st.secrets["sheet_id"], [info["est"]])
                vr = res.get("valueRanges", [{}])[0]
                prev_est = vr.get("values", [[""]])[0][0] if vr.get("values") else ""
                if not prev_est:
                    st.error("No hay marca de inicio registrada.")
                    pedir_rerun()
                    return
                inicio = parse_datetime(prev_est)
            except Exception as e:
                st.error(f"Error leyendo marca de inicio: {e}")
                pedir_rerun()
                return

        fin = _argentina_now_global()
        if fin <= inicio:
            st.error("Hora fin previa a hora inicio.")
            batch_write([(info["est"], "")])
            pedir_rerun()
            return

        partes = []
        cursor = inicio
        while cursor.date() < fin.date():
            medianoche = datetime.combine(
                cursor.date() + timedelta(days=1), dt_time(0, 0)
            ).replace(tzinfo=cursor.tzinfo)
            partes.append((cursor, medianoche))
            cursor = medianoche
        if cursor < fin:
            partes.append((cursor, fin))

        updates = []
        for (p_inicio, p_fin) in partes:
            segs = int((p_fin - p_inicio).total_seconds())
            cfg_fecha = get_day_config(p_inicio.date())
            materias_fecha = cfg_fecha["USERS"][usuario]
            info_fecha = materias_fecha.get(materia)
            categoria = cfg["USERS"][usuario][materia].get("categoria", "Estudio")
            if info_fecha is None and categoria in {"Trabajo", "Extracurricular"}:
                info_fecha = next(
                    (
                        candidate for candidate in materias_fecha.values()
                        if candidate.get("categoria") == categoria
                    ),
                    None,
                )
            if info_fecha is None:
                raise ValueError(
                    f"No hay una columna para {materia!r} el {p_inicio.date():%d/%m/%Y}."
                )
            time_cell_for_row = info_fecha["time"]
            
            try:
                res2 = sheets_batch_get(st.secrets["sheet_id"], [time_cell_for_row])
                vr2 = res2.get("valueRanges", [{}])[0]
                prev_raw = vr2.get("values", [[""]])[0][0] if vr2.get("values") else ""
            except:
                prev_raw = ""
            new_secs = parse_time_cell_to_seconds(prev_raw) + segs
            updates.append((time_cell_for_row, segundos_a_hms(new_secs)))

        updates.append((info["est"], ""))
        batch_write(updates)
        st.session_state["materia_activa"] = None
        st.session_state["inicio_dt"] = None
        st.session_state["selector_materia_rapido"] = "Apagado"
    except Exception as e:
        st.error(f"stop_materia error: {e}")
    finally:
        pedir_rerun()

def seleccionar_materia_rapida_callback(usuario, materias_por_opcion):
    """Inicia, cambia o apaga la materia desde el slider."""
    seleccion = st.session_state.get("selector_materia_rapido", "Apagado")
    materia_destino = materias_por_opcion.get(seleccion)
    materia_origen = st.session_state.get("materia_activa")

    if materia_destino == materia_origen:
        return

    if materia_origen is not None:
        stop_materia_callback(usuario, materia_origen)
        if st.session_state.get("materia_activa") is not None:
            st.session_state["selector_materia_rapido"] = materia_origen
            pedir_rerun()
            return

    if materia_destino is not None:
        start_materia_callback(usuario, materia_destino)
    else:
        st.session_state["selector_materia_rapido"] = "Apagado"
        pedir_rerun()

def main():
    if st.session_state.get("clear_cache_estudio", False):
        cargar_datos_unificados.clear()
        st.session_state["clear_cache_estudio"] = False

    if st.session_state.get("_do_rerun", False):
        st.session_state["_do_rerun"] = False
        st.rerun()
        
    if "usuario_seleccionado" not in st.session_state or st.session_state["usuario_seleccionado"] not in ["Facundo", "Iván"]:
        st.error("Error: Usuario no seleccionado.")
        st.stop()

    st_autorefresh(interval=15_000, debounce=True, key="estudio-live-refresh")

    hoy_str = _argentina_now_global().strftime("%Y-%m-%d")
    datos_globales = cargar_datos_unificados(hoy_str)
    
    cfg = get_day_config()
    USERS_LOCAL = cfg["USERS"]
    datos = datos_globales["users_data"]

    USUARIO_ACTUAL = st.session_state["usuario_seleccionado"]
    OTRO_USUARIO = "Iván" if USUARIO_ACTUAL == "Facundo" else "Facundo"

    materia_en_curso = st.session_state.get("materia_activa")
    inicio_dt = st.session_state.get("inicio_dt")

    if materia_en_curso is None:
        for m, est_raw in datos[USUARIO_ACTUAL]["estado"].items():
            if str(est_raw).strip() != "":
                try:
                    inicio_dt_sheet = parse_datetime(est_raw)
                    st.session_state["materia_activa"] = m
                    st.session_state["inicio_dt"] = inicio_dt_sheet
                    materia_en_curso = m
                    inicio_dt = inicio_dt_sheet
                except Exception:
                    pass
                break

    usuario_estudiando = materia_en_curso is not None
    info_materia_activa = (
        USERS_LOCAL[USUARIO_ACTUAL].get(materia_en_curso, {})
        if materia_en_curso else {}
    )
    categoria_activa = info_materia_activa.get("categoria", "Estudio")
    tiene_extracurricular = USUARIO_ACTUAL == "Facundo" and any(
        info.get("categoria") == "Extracurricular"
        for info in USERS_LOCAL[USUARIO_ACTUAL].values()
    )
    materia_otro = next((m for m, v in datos[OTRO_USUARIO]["estado"].items() if str(v).strip() != ""), "")
    otro_estudiando = materia_otro != ""

    # --- PALETAS Y COLORES (10 NIVELES: 0 al 9) ---
    if usuario_estudiando and otro_estudiando:
        COLOR_PRINCIPAL = "#00b0ff"
        COLOR_RGBA = "rgba(0, 176, 255, 0.2)"
        emoji_principal = "🔵"
        PALETTE = {
            0: "#161b22",
            1: "#041629",
            2: "#062240",
            3: "#082d56",
            4: "#0a396d",
            5: "#00487d",
            6: "#005c9e",
            7: "#0070c0",
            8: "#008df5",
            9: "#00b0ff"
        }
    elif usuario_estudiando:
        COLOR_PRINCIPAL = "#00e676"
        COLOR_RGBA = "rgba(0, 230, 118, 0.2)"
        emoji_principal = "🟢"
        PALETTE = {
            0: "#161b22",
            1: "#051f11",
            2: "#08331b",
            3: "#0a4726",
            4: "#0a592e",
            5: "#0c6e39",
            6: "#0e8544",
            7: "#119c50",
            8: "#18ba62",
            9: "#00e676"
        }
    else:
        COLOR_PRINCIPAL = "#9aa0a6"
        COLOR_RGBA = "rgba(154, 160, 166, 0.18)"
        emoji_principal = "⚪"
        PALETTE = {
            0: "#161b22",
            1: "#292d33",
            2: "#363b43",
            3: "#444a53",
            4: "#535a64",
            5: "#626a75",
            6: "#727a85",
            7: "#828a95",
            8: "#8d959f",
            9: "#9aa0a6"
        }
    
    cargar_estilos(COLOR_PRINCIPAL, COLOR_RGBA)

    # --- CÁLCULOS DEL OTRO USUARIO ---
    tiempo_otro_hms = ""
    tiempo_otro_hoy_hms = ""
    texto_actividad_otro = ""
    materia_otro_html = html_escape(materia_otro)
    if otro_estudiando:
        try:
            ahora_otro = _argentina_now_global()
            inicio_otro = parse_datetime(datos[OTRO_USUARIO]["estado"][materia_otro])
            tiempo_otro_seg = max(0, int((ahora_otro - inicio_otro).total_seconds()))
            tiempo_otro_hms = segundos_a_hms(tiempo_otro_seg)

            inicio_hoy_otro = datetime.combine(
                ahora_otro.date(), dt_time.min
            ).replace(tzinfo=ahora_otro.tzinfo)
            inicio_contable_hoy = max(inicio_otro, inicio_hoy_otro)
            guardado_hoy = hms_a_segundos(
                datos[OTRO_USUARIO]["tiempos"].get(materia_otro, "00:00:00")
            )
            tiempo_otro_hoy_seg = guardado_hoy + max(
                0, int((ahora_otro - inicio_contable_hoy).total_seconds())
            )
            tiempo_otro_hoy_hms = segundos_a_hms(tiempo_otro_hoy_seg)

            categoria_otro = USERS_LOCAL[OTRO_USUARIO].get(
                materia_otro, {}
            ).get("categoria", "Estudio")
            if categoria_otro == "Trabajo":
                texto_actividad_otro = "está trabajando"
            elif categoria_otro == "Extracurricular":
                texto_actividad_otro = f"está estudiando {materia_otro_html}"
            else:
                texto_actividad_otro = f"está estudiando {materia_otro_html}"
        except Exception:
            otro_estudiando = False

    tiempo_anadido_seg = 0
    if usuario_estudiando and inicio_dt is not None:
        tiempo_anadido_seg = int((_argentina_now_global() - inicio_dt).total_seconds())

    ahora_argentina = _argentina_now_global()
    inicio_ventana_7_dias = datetime.combine(
        ahora_argentina.date() - timedelta(days=6), dt_time.min
    ).replace(tzinfo=ahora_argentina.tzinfo)
    tiempos_7_dias = dict(
        datos_globales["tiempos_ultimos_7_dias"].get(USUARIO_ACTUAL, {})
    )
    if usuario_estudiando and inicio_dt is not None and materia_en_curso is not None:
        inicio_a_contar = max(inicio_dt, inicio_ventana_7_dias)
        tiempos_7_dias[materia_en_curso] = tiempos_7_dias.get(materia_en_curso, 0) + max(
            0, int((ahora_argentina - inicio_a_contar).total_seconds())
        )

    materias_ordenadas = sorted(
        USERS_LOCAL[USUARIO_ACTUAL],
        key=lambda materia: tiempos_7_dias.get(materia, 0),
        reverse=True,
    )
    materias_por_opcion_slider = {"Apagado": None}
    materias_por_opcion_slider.update(
        {materia: materia for materia in materias_ordenadas}
    )
    opciones_slider = ["Apagado", *materias_ordenadas]

    # --- SUMAR TODOS LOS TIEMPOS DE LAS MATERIAS ---
    total_segs = 0
    for materia, info in USERS_LOCAL[USUARIO_ACTUAL].items():
        if info.get("excluir"):
            continue
        
        base_seg = hms_a_segundos(datos[USUARIO_ACTUAL]["tiempos"][materia])
        if usuario_estudiando and materia == materia_en_curso:
            base_seg += max(0, tiempo_anadido_seg)
        
        total_segs += base_seg

    total_min = total_segs / 60
    total_hms = segundos_a_hms(total_segs)
    materias_extra = [
        materia for materia, info in USERS_LOCAL[USUARIO_ACTUAL].items()
        if info.get("categoria") == "Extracurricular"
    ]
    extracurricular_seg = sum(
        hms_a_segundos(datos[USUARIO_ACTUAL]["tiempos"][materia])
        for materia in materias_extra
    )
    if categoria_activa == "Extracurricular":
        extracurricular_seg += max(0, tiempo_anadido_seg)
    objetivo_extracurricular_seg = 60 * 60
    extracurricular_pct = min(
        extracurricular_seg / objetivo_extracurricular_seg, 1.0
    ) * 100
    extracurricular_hms = segundos_a_hms(extracurricular_seg)
    objetivo_extracurricular_hms = segundos_a_hms(objetivo_extracurricular_seg)
    historial_diario_usuario = (
        datos_globales["historial_diario_facu"]
        if USUARIO_ACTUAL == "Facundo"
        else datos_globales["historial_diario_ivan"]
    )
    records_estudio = calcular_records_estudio(
        historial_diario_usuario,
        _argentina_now_global().date(),
        segundos_hoy=total_segs,
    )
    racha_record_valor = (
        f'{records_estudio["racha_dias"]} día'
        f'{"s" if records_estudio["racha_dias"] != 1 else ""}'
        if records_estudio["racha_dias"]
        else "—"
    )
    if records_estudio["racha_inicio"]:
        if records_estudio["racha_inicio"] == records_estudio["racha_fin"]:
            racha_record_detalle = records_estudio["racha_fin"].strftime("%d/%m/%Y")
        else:
            racha_record_detalle = (
                f'{records_estudio["racha_inicio"].strftime("%d/%m/%Y")} – '
                f'{records_estudio["racha_fin"].strftime("%d/%m/%Y")}'
            )
    else:
        racha_record_detalle = "Todavía sin rachas"
    diario_record_valor = (
        segundos_a_hms(records_estudio["diario_segundos"])
        if records_estudio["diario_segundos"]
        else "—"
    )
    diario_record_detalle = (
        records_estudio["diario_fecha"].strftime("%d/%m/%Y")
        if records_estudio["diario_fecha"]
        else "Todavía sin registros"
    )

    # --- OBJETIVO UNICO ---
    m_obj = datos_globales["objs"][USUARIO_ACTUAL]
    objetivo_hms = segundos_a_hms(int(m_obj * 60))
    progreso_pct = (
        min(total_min / max(1.0, m_obj), 1.0) * 100
        if m_obj > 0
        else 100.0
    )

    if m_obj > 0 and progreso_pct >= 100:
        COLOR_PRINCIPAL = "#ff9800"
        COLOR_RGBA = "rgba(255, 152, 0, 0.2)"
        emoji_principal = "🟠"
        PALETTE = {
            0: "#161b22",
            1: "#291600",
            2: "#402200",
            3: "#562d00",
            4: "#6e3a00",
            5: "#854600",
            6: "#9e5300",
            7: "#b86100",
            8: "#d97400",
            9: "#ff9800"
        }
        cargar_estilos(COLOR_PRINCIPAL, COLOR_RGBA)
        
        if "show_celebration" not in st.session_state:
            st.session_state.show_celebration = True

    if st.session_state.get("show_celebration", False):
        st.balloons()
        st.session_state.show_celebration = False

    # Hora de fin estimada
    hora_fin_html = "<div></div>"
    materia_actual_excluida = USERS_LOCAL[USUARIO_ACTUAL].get(materia_en_curso, {}).get("excluir", False) if materia_en_curso else False
    if usuario_estudiando and not materia_actual_excluida and total_min < m_obj:
        minutos_restantes = m_obj - total_min
        hora_fin_obj = _argentina_now_global() + timedelta(minutes=minutos_restantes)
        hora_fin_html = f'<div style="color:#aaa;">Terminás a las {hora_fin_obj.strftime("%H:%M")}</div>'

    # --- CÁLCULO DE RACHA (STREAK) ---
    user_hist = datos_globales["hist_facu"] if USUARIO_ACTUAL == "Facundo" else datos_globales["hist_ivan"]
    reversed_hist = user_hist[::-1]
    streak = 0
    if reversed_hist[0] > 0:
        for val in reversed_hist:
            if val > 0: streak += 1
            else: break
    elif len(reversed_hist) > 1 and reversed_hist[1] > 0:
        for val in reversed_hist[1:]:
            if val > 0: streak += 1
            else: break

    if streak > 1:
        streak_html = f'<div style="display:flex; align-items:center; gap: 4px;"><span style="font-size: 0.9rem;">🔥</span><span style="color: #ff9800; font-weight: bold; font-size: 0.9rem;">Racha: {streak} días</span></div>'
    elif streak == 1:
        streak_html = f'<div style="display:flex; align-items:center; gap: 4px;"><span style="font-size: 0.9rem;">🔥</span><span style="color: #ff9800; font-weight: bold; font-size: 0.9rem;">Racha: {streak} día</span></div>'
    else:
        streak_html = f'<div></div>'

    # --- TARJETA PRINCIPAL DE RESUMEN ---
    with st.container():
        st.markdown(f"""
            <div style="background-color: #1e1e1e; padding: 15px; border-radius: 10px; position: relative; z-index: 10;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom: 12px;">
                    {streak_html}
                    <div></div>
                </div>
                <div style="width: 100%; font-size: 2.2rem; font-weight: bold; color: #fff; line-height: 1;">{total_hms}</div>
                <div style="width:100%; background-color:#333; border-radius:10px; height:12px; margin: 15px 0;">
                    <div class="progress-light-sweep" style="width:{progreso_pct}%; background-color:{COLOR_PRINCIPAL}; height:100%; border-radius:10px; transition: width 0.5s;"></div>
                </div>
                <div style="display:flex; justify-content:space-between; color:#888;">
                    {hora_fin_html}
                    <div>{objetivo_hms}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        if tiene_extracurricular:
            st.markdown(f"""
                <div style="background-color:#1e1e1e; padding:15px; border-radius:10px; margin-top:10px;">
                    <div style="display:flex; justify-content:space-between; color:#c3c8ce; margin-bottom:8px;">
                        <span>Extracurricular</span>
                        <span>{extracurricular_hms} / {objetivo_extracurricular_hms}</span>
                    </div>
                    <div style="width:100%; background-color:#333; border-radius:10px; height:8px;">
                        <div class="progress-light-sweep" style="width:{extracurricular_pct}%; background-color:{COLOR_PRINCIPAL}; height:100%; border-radius:10px; transition:width .5s;"></div>
                    </div>
                </div>
            """, unsafe_allow_html=True)

        if usuario_estudiando:
            st.markdown(generar_particulas(COLOR_PRINCIPAL), unsafe_allow_html=True)
        else:
            st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)
        
# --- HEATMAP DE HISTORIAL (MAPEADO POR FECHA EXACTA) ---
        max_val_hist = max(user_hist) if max(user_hist) > 0 else 1.0
        cells_html = ""
        for val in user_hist:
            if val <= 0:
                level = 0
            else:
                ratio = val / max_val_hist
                if ratio <= 0.11: level = 1
                elif ratio <= 0.22: level = 2
                elif ratio <= 0.33: level = 3
                elif ratio <= 0.44: level = 4
                elif ratio <= 0.55: level = 5
                elif ratio <= 0.66: level = 6
                elif ratio <= 0.77: level = 7
                elif ratio <= 0.88: level = 8
                else: level = 9

            color_celda = PALETTE[level]
            val_str = f"{int(val)} hs" if val == int(val) else f"{val:.1f} hs"
            cells_html += f'<div class="heatmap-cell" style="background-color: {color_celda}; width: 25px; height: 25px; border-radius: 4px;" title="{val_str}"></div>'

        st.markdown(f"""
            <div style="
                background-color: #1e1e1e;
                padding: 15px;
                border-radius: 10px;
                display: flex;
                flex-direction: column;
                align-items: center;
                gap: 8px;
            ">
                <div style="
                    display: grid;
                    grid-template-columns: repeat(10, 25px);
                    grid-template-rows: repeat(3, 25px);
                    gap: 5px;
                    justify-content: center;
                    font-family: sans-serif;
                ">
                    {cells_html}
                </div>
            </div>
        """, unsafe_allow_html=True)

        if tiene_extracurricular:
            valores_extra_heatmap = list(
                datos_globales["hist_extracurricular_facu"]
            )
            if valores_extra_heatmap:
                valores_extra_heatmap[-1] = extracurricular_seg / 3600
            max_extra = max(valores_extra_heatmap) if valores_extra_heatmap else 0
            max_extra = max_extra if max_extra > 0 else 1
            celdas_extra_html = ""
            for valor in valores_extra_heatmap:
                if valor <= 0:
                    nivel = 0
                else:
                    proporcion = valor / max_extra
                    nivel = min(9, max(1, int(proporcion * 9 + 0.999)))
                color_celda = PALETTE[nivel]
                etiqueta = f"{valor:.1f} h" if valor != int(valor) else f"{int(valor)} h"
                celdas_extra_html += (
                    f'<div class="heatmap-cell" style="background-color:{color_celda}; '
                    f'width:25px; height:25px; border-radius:4px;" title="{etiqueta}"></div>'
                )
            st.markdown(f"""
                <div style="background-color:#1e1e1e; padding:15px; border-radius:10px; margin-top:10px;">
                    <div style="color:#a3adb7; font-size:.9rem; margin-bottom:8px;">Extracurricular · últimos 30 días</div>
                    <div style="display:grid; grid-template-columns:repeat(10,25px); grid-template-rows:repeat(3,25px); gap:5px; justify-content:center;">
                        {celdas_extra_html}
                    </div>
                </div>
            """, unsafe_allow_html=True)

        st.markdown(f"""
            <div class="record-grid">
                <div class="record-card">
                    <div class="record-label">🏆 Racha récord</div>
                    <div class="record-value" style="color:{COLOR_PRINCIPAL};">{racha_record_valor}</div>
                    <div class="record-detail">{racha_record_detalle}</div>
                </div>
                <div class="record-card">
                    <div class="record-label">⏱ Récord en un día</div>
                    <div class="record-value" style="color:{COLOR_PRINCIPAL};">{diario_record_valor}</div>
                    <div class="record-detail">{diario_record_detalle}</div>
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

        # --- ESTADO DEL OTRO USUARIO ---
        if otro_estudiando:
            st.markdown(f"""
                <div style="
                    background-color: #1e1e1e;
                    padding: 10px 15px;
                    border-radius: 10px;
                    border-left: 4px solid {COLOR_PRINCIPAL};
                    font-size: 1rem;
                    color: #fff;
                    display: flex;
                    align-items: center;
                    justify-content: space-between;
                ">
                    <span style="display:flex; flex-direction:column; gap:3px;">
                        <span>
                            <strong>{html_escape(OTRO_USUARIO)}</strong> {texto_actividad_otro} hace
                            <span style="color:{COLOR_PRINCIPAL}; font-family:'Courier New',monospace; font-weight:bold;">{tiempo_otro_hms}</span>
                        </span>
                        <span style="color:#a3adb7; font-size:.82rem;">
                            Hoy en {materia_otro_html} · {tiempo_otro_hoy_hms}
                        </span>
                    </span>
                    <span>{emoji_principal}</span>
                </div>
            """, unsafe_allow_html=True)
            st.markdown("<div style='height:1rem;'></div>", unsafe_allow_html=True)

        if "Apagado" not in opciones_slider:
            opciones_slider.insert(0, "Apagado")
            materias_por_opcion_slider["Apagado"] = None

        materia_seleccionada_slider = (
            materia_en_curso
            if materia_en_curso in materias_por_opcion_slider.values()
            else "Apagado"
        )
        if materia_seleccionada_slider not in opciones_slider:
            materia_seleccionada_slider = "Apagado"
        st.session_state["selector_materia_rapido"] = materia_seleccionada_slider
        indice_slider = next(
            (i for i, opcion in enumerate(opciones_slider)
             if opcion == materia_seleccionada_slider),
            0,
        )
        progreso_slider_pct = (
            round(indice_slider * 100 / (len(opciones_slider) - 1))
            if len(opciones_slider) > 1
            else 0
        )
        st.markdown(
            f"""
            <style>
            div[data-testid="stSlider"] .react-aria-SliderTrack > :first-child,
            div[data-testid="stSlider"] [class*="e23vpic5"] {{
                background: linear-gradient(
                    to right,
                    #454545 0%,
                    {COLOR_PRINCIPAL} 0%,
                    {COLOR_PRINCIPAL} {progreso_slider_pct}%,
                    #454545 {progreso_slider_pct}%
                ) !important;
                height: 10px !important;
                border-radius: 999px !important;
            }}
            </style>
            """,
            unsafe_allow_html=True,
        )
        st.select_slider(
            "Materia",
            options=opciones_slider,
            key="selector_materia_rapido",
            label_visibility="collapsed",
            on_change=seleccionar_materia_rapida_callback,
            args=(USUARIO_ACTUAL, materias_por_opcion_slider),
        )

        if usuario_estudiando:
            if st.button("🔄 Actualizar", use_container_width=True):
                cargar_datos_unificados.clear()
                st.rerun()
        
    # --- TARJETAS DE MATERIAS ---
    mis_materias = USERS_LOCAL[USUARIO_ACTUAL]
    for materia in mis_materias:
        base_seg = hms_a_segundos(datos[USUARIO_ACTUAL]["tiempos"][materia])
        tiempo_total_seg = base_seg
        en_curso = materia_en_curso == materia

        if en_curso:
            tiempo_total_seg += max(0, tiempo_anadido_seg)

        tiempo_display = segundos_a_hms(tiempo_total_seg)
        estado_visible = {
            "Estudio": "Estudiando...",
            "Trabajo": "Trabajando...",
            "Extracurricular": "Extracurricular...",
        }.get(USERS_LOCAL[USUARIO_ACTUAL][materia].get("categoria", "Estudio"), "Estudiando...")
        badge_html = f'<div class="status-badge status-active">{emoji_principal} {estado_visible}</div>' if en_curso else ''
        
        html_card = f"""<div class="materia-card"><div class="materia-title">{materia}</div>{badge_html}<div class="materia-time">{tiempo_display}</div></div>"""

        with st.container():
            st.markdown(html_card, unsafe_allow_html=True)

            key_start = sanitize_key(f"start_{USUARIO_ACTUAL}_{materia}")
            key_stop = sanitize_key(f"stop_{USUARIO_ACTUAL}_{materia}")
            key_disabled = sanitize_key(f"dis_{USUARIO_ACTUAL}_{materia}")

            cols = st.columns([1,1,1])
            with cols[0]:
                if en_curso:
                    st.button(f"⛔ DETENER {materia[:14]}", key=key_stop, use_container_width=True,
                              on_click=stop_materia_callback, args=(USUARIO_ACTUAL, materia))
                else:
                    if materia_en_curso is None:
                        st.button("▶ INICIAR", key=key_start, use_container_width=True,
                                  on_click=start_materia_callback, args=(USUARIO_ACTUAL, materia))
                    else:
                        st.button("...", disabled=True, key=key_disabled, use_container_width=True)

            with cols[1]:
                with st.expander("🛠️ Corregir tiempo manualmente"):
                    input_key = f"input_{sanitize_key(materia)}"
                    new_val = st.text_input("Tiempo (HH:MM:SS)", value=datos[USUARIO_ACTUAL]["tiempos"][materia], key=input_key)

                    def save_correction_callback(materia_key):
                        if st.session_state.get("materia_activa") is not None:
                            st.error("⛔ No podés corregir el tiempo mientras estás estudiando.")
                            pedir_rerun()
                            return

                        val = st.session_state.get(f"input_{sanitize_key(materia_key)}", "").strip()
                        if ":" not in val:
                            st.error("Formato inválido (debe ser HH:MM:SS)")
                            pedir_rerun()
                            return

                        try:
                            segs = hms_a_segundos(val)
                            hhmmss = segundos_a_hms(segs)
                            cfg_corr = get_day_config()
                            time_cell_for_row = cfg_corr["USERS"][USUARIO_ACTUAL][materia_key]["time"]
                            batch_write([(time_cell_for_row, hhmmss)])
                            st.success("Tiempo corregido correctamente.")
                        except Exception as e:
                            st.error(f"Error al corregir tiempo: {e}")
                        finally:
                            pedir_rerun()

                    if en_curso or usuario_estudiando:
                        st.info("⛔ No podés corregir el tiempo mientras estás estudiando.")
                    else:
                        if st.button("Guardar Corrección", key=f"save_{sanitize_key(materia)}", on_click=save_correction_callback, args=(materia,)):
                            pass

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        st.error(f"Error crítico en main(): {e}")
        if st.sidebar.button("Reiniciar sesión"):
            st.session_state.clear()
            st.rerun()

