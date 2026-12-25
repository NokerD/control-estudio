import re
import markdown
import json
import time
import requests
from datetime import datetime, date, timedelta, time as dt_time
import streamlit as st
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

def cargar_estilos(
    color_principal="#00e676",
    color_principal_rgba="rgba(0, 230, 118, 0.2)",
):
    st.markdown(f"""
        <style>
        /* Forzar modo oscuro permanente */
        .stApp {{
            --temporizador-acento: {color_principal};
            --temporizador-acento-rgba: {color_principal_rgba};
            background-color: #0e1117 !important;
            color: #ffffff !important;
        }}

        * {{
            scrollbar-width: none !important;
            -ms-overflow-style: none !important;
        }}
        *::-webkit-scrollbar {{
            display: none !important;
            width: 0 !important;
            height: 0 !important;
        }}

        div[data-testid="stMainBlockContainer"],
        div[data-testid="stAppViewBlockContainer"],
        .block-container {{
            padding-top: 3rem !important;
            padding-bottom: calc(100vh + 8rem) !important;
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

        @keyframes progressBarLightSweep {{
            0% {{ transform: translateX(-160%) skewX(-20deg); opacity: 0; }}
            12% {{ transform: translateX(-160%) skewX(-20deg); opacity: 0; }}
            20% {{ transform: translateX(-80%) skewX(-20deg); opacity: 0.6; }}
            78% {{ transform: translateX(420%) skewX(-20deg); opacity: 0.6; }}
            90%, 100% {{ transform: translateX(650%) skewX(-20deg); opacity: 0; }}
        }}
        .plan-progress-row {{ margin-top: 14px; }}
        .plan-progress-header {{
            display: flex;
            justify-content: space-between;
            gap: 12px;
            color: #d8d8d8;
            font-size: 0.92rem;
            margin-bottom: 6px;
        }}
        .plan-progress-label {{ font-weight: 600; }}
        .plan-progress-meta {{ color: #888; white-space: nowrap; }}
        .total-time-row {{
            width: 100%;
            display: flex;
            align-items: baseline;
            justify-content: space-between;
            gap: 12px;
            margin-top: 12px;
        }}
        .total-time-value {{
            font-size: 2.2rem;
            font-weight: bold;
            color: #fff;
            line-height: 1;
        }}
        .timer-summary-card {{
            background-color: #1e1e1e;
            padding: 15px;
            border-radius: 12px;
            margin-bottom: 12px;
        }}
        .timer-estimate {{
            color: #888;
            margin-top: 12px;
        }}
        .other-user-card {{
            background-color: #1e1e1e;
            margin: 12px 0;
            padding: 10px 15px;
            border-radius: 10px;
            border-left: 4px solid #9aa0a6;
            color: #d8d8d8;
            font-size: .95rem;
        }}
        .other-user-card span {{ color: #888; }}
        .plan-progress-track {{
            width: 100%;
            height: 10px;
            background-color: #333;
            border-radius: 10px;
            overflow: hidden;
        }}
        .plan-progress-fill {{
            height: 100%;
            border-radius: 10px;
            transition: width 0.5s;
        }}
        .plan-progress-fill.progress-light-sweep {{
            position: relative;
            overflow: hidden;
            isolation: isolate;
        }}
        .plan-progress-fill.progress-light-sweep::after {{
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
            .plan-progress-fill.progress-light-sweep::after {{
                animation: none !important;
            }}
        }}

        .record-grid {{
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 10px;
            margin-top: 7px;
        }}
        .record-grid-combined {{
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }}
        .record-grid-combined .record-card {{
            grid-column: 1 / -1;
            width: calc(50% - 5px);
            box-sizing: border-box;
            justify-self: center;
        }}
        .record-grid-combined.record-grid-reviews {{
            grid-template-columns: repeat(2, minmax(0, 1fr));
        }}
        .record-grid-combined.record-grid-reviews .record-card {{
            grid-column: auto;
            width: 100%;
            justify-self: stretch;
        }}
        .record-card {{
            min-width: 0;
            padding: 12px 14px;
            border: none;
            border-radius: 10px;
            background: transparent;
        }}
        .record-summary {{
            display: flex;
            align-items: center;
            justify-content: center;
            gap: 8px;
            color: #fff;
            font-size: 1.3rem;
            font-weight: 700;
            line-height: 1.2;
            font-variant-numeric: tabular-nums;
            white-space: nowrap;
        }}
        @media (max-width: 520px) {{
            .record-grid {{ grid-template-columns: 1fr; gap: 7px; }}
            .record-grid-combined {{ grid-template-columns: 1fr; }}
            .record-grid-combined .record-card {{ width: 100%; }}
            .record-grid-combined.record-grid-reviews {{ grid-template-columns: 1fr; }}
            .record-card {{ padding: 10px; }}
            .record-summary {{ font-size: 1.12rem; }}
            .total-time-value {{ font-size: 1.85rem; }}
        }}

        .st-key-tarjeta-resumen {{
            background-color: #1e1e1e;
            padding: 15px;
            border-radius: 10px;
            position: relative;
            z-index: 10;
        }}

        .st-key-selector_materia_rapido {{
            --primary-color: {color_principal} !important;
            --st-primary-color: {color_principal} !important;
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

        .st-key-selector_mapa_calor {{
            --primary-color: {color_principal} !important;
            --st-primary-color: {color_principal} !important;
            accent-color: {color_principal} !important;
            position: absolute !important;
            top: 15px !important;
            right: 15px !important;
            z-index: 21 !important;
            width: 24px !important;
            height: 24px !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] {{
            --primary-color: {color_principal} !important;
            --st-primary-color: {color_principal} !important;
            accent-color: {color_principal} !important;
            min-height: 24px !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] label {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            width: 24px !important;
            height: 24px !important;
            margin: 0 !important;
            padding: 0 !important;
        }}
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] [class*="e1e6q2zh4"] {{
            width: 24px !important;
            height: 24px !important;
            margin-top: 0 !important;
            border: 2px solid {color_principal} !important;
            border-radius: 50% !important;
            background-color: #1e1e1e !important;
            box-sizing: border-box !important;
            box-shadow: 0 0 8px {color_principal_rgba} !important;
        }}
        .st-key-selector_mapa_calor [data-testid="stCheckbox"]:has(input:checked) [class*="e1e6q2zh4"],
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] label[data-selected="true"] [class*="e1e6q2zh4"],
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] [aria-checked="true"] [class*="e1e6q2zh4"],
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] [class*="e1e6q2zh4"]:has(svg),
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] [class*="e1e6q2zh4"][aria-checked="true"],
        .st-key-selector_mapa_calor [data-testid="stCheckbox"] [class*="e1e6q2zh4"][data-selected="true"] {{
            border-color: {color_principal} !important;
            background-color: {color_principal} !important;
        }}
        .st-key-selector_mapa_calor input[type="checkbox"] {{
            -webkit-appearance: none !important;
            appearance: none !important;
            width: 24px !important;
            height: 24px !important;
            margin: 0 !important;
            padding: 0 !important;
            border: 2px solid {color_principal} !important;
            border-radius: 50% !important;
            background-color: #1e1e1e !important;
            box-shadow: 0 0 8px {color_principal_rgba} !important;
            transition: background-color 0.25s ease, box-shadow 0.25s ease !important;
            cursor: pointer !important;
        }}
        .st-key-selector_mapa_calor input[type="checkbox"]:checked {{
            border-color: {color_principal} !important;
            background-color: {color_principal} !important;
            background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath fill='none' stroke='%23fff' stroke-width='3' stroke-linecap='round' stroke-linejoin='round' d='m5 12 4 4L19 6'/%3E%3C/svg%3E") !important;
            background-position: center !important;
            background-repeat: no-repeat !important;
            background-size: 16px 16px !important;
        }}

        .status-badge {{ display: inline-block; padding: 5px 10px; border-radius: 12px; font-size: 0.9rem; font-weight: bold; margin-bottom: 10px; }}
        .status-active {{ background-color: {color_principal_rgba}; color: {color_principal}; border: 1px solid {color_principal}; }}

        div.stButton > button {{ font-size: 1.2rem !important; font-weight: bold !important; border-radius: 12px !important; }}
        .btn-grande div[data-testid="stButton"] button {{ height: 3.5rem !important; }}

        div[data-testid="stColumns"] {{ align-items: flex-start !important; }}

        /* ESTILO DEL HEATMAP (GITHUB) */
        .heatmap-cell {{
            width: 25.5px;
            height: 25.5px;
            border-radius: 4px;
            transition: filter 0.15s ease;
        }}
        .heatmap-cell:hover {{
            filter: brightness(1.3);
            cursor: pointer;
        }}
        .heatmap-grid {{
            display: grid;
            grid-template-columns: repeat(10, 25.5px);
            grid-template-rows: repeat(3, 25.5px);
            gap: 5px;
            justify-content: center;
        }}
        
        </style>
    """, unsafe_allow_html=True)



def generar_particulas(color, cantidad):
    cantidad = max(0, int(cantidad))
    if cantidad == 0:
        return ""

    elementos = []
    for indice in range(cantidad):
        izquierda = 5 + (indice * 37) % 90
        duracion = 4.5 + (indice % 8) * 0.45
        demora = (indice % 9) * 0.55
        elementos.append(
            '<div class="particle" '
            f'style="left:{izquierda}%; animation-duration:{duracion:.2f}s; '
            f'animation-delay:{demora:.2f}s;"></div>'
        )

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
    </style>
    <div class="particles-container">
        PARTICULAS_HTML
    </div>
    """.replace("COLOR_PARTICULA", color).replace(
        "PARTICULAS_HTML", "".join(elementos)
    )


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


def calcular_records_estudio(
    historial_diario, fecha_actual, segundos_hoy=0, meta_racha_segundos=0
):
    """Obtiene los récords del año en curso con la meta de cada fecha."""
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
        if fecha < FECHA_CAMBIO_META_ESTUDIO:
            meta_de_esa_fecha = META_ESTUDIO_ANTES_CAMBIO_SEG
        elif fecha < FECHA_META_ESTUDIO_3H:
            meta_de_esa_fecha = META_ESTUDIO_ENTRE_CAMBIOS_SEG
        elif fecha < FECHA_META_ESTUDIO_4H:
            meta_de_esa_fecha = META_ESTUDIO_DURANTE_3H_SEG
        elif fecha < FECHA_META_ESTUDIO_0H:
            meta_de_esa_fecha = META_ESTUDIO_HASTA_CERO_SEG
        elif fecha < FECHA_META_ESTUDIO_4H_REACTIVADA:
            meta_de_esa_fecha = META_ESTUDIO_DESDE_CAMBIO_SEG
        else:
            meta_de_esa_fecha = meta_racha_segundos
        if dias[fecha] >= max(1, meta_de_esa_fecha):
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
def _cargar_datos_unificados_base(fecha_str):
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


@st.cache_data(ttl=10)
def cargar_datos_unificados(fecha_str, usuario=None):
    """Adapta las hojas de los dos usuarios al modelo del temporizador local."""
    base = _cargar_datos_unificados_base(fecha_str)
    usuario = usuario or st.session_state.get("usuario_seleccionado", "Facundo")
    historial_estudio = (
        base["historial_diario_facu"] if usuario == "Facundo"
        else base["historial_diario_ivan"]
    )
    historial_trabajo = base["historial_trabajo_facu"] if usuario == "Facundo" else {}
    historial_extra = base["historial_extracurricular_facu"] if usuario == "Facundo" else {}

    def segundos_desde_horas(valores):
        return [max(0, int(round(float(valor or 0) * 3600))) for valor in valores]

    return {
        **base,
        "hist_facu": segundos_desde_horas(
            base["hist_facu"] if usuario == "Facundo" else base["hist_ivan"]
        ),
        "hist_trabajo": segundos_desde_horas(
            base["hist_trabajo_facu"] if usuario == "Facundo" else []
        ),
        "hist_extracurricular": segundos_desde_horas(
            base["hist_extracurricular_facu"] if usuario == "Facundo" else []
        ),
        "historial_diario": historial_estudio,
        "historial_trabajo_diario": historial_trabajo,
        "historial_extracurricular_diario": historial_extra,
        "historial_trabajo_facu": base["historial_trabajo_facu"],
        "tiempos_ivan": {
            materia: hms_a_segundos(valor)
            for materia, valor in base["users_data"]["Iván"]["tiempos"].items()
        },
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



def calcular_racha_actual(historial_diario, fecha_actual, segundos_hoy=0):
    """Cuenta los días consecutivos con estudio del año en curso."""
    inicio_anio = date(fecha_actual.year, 1, 1)
    dias = {
        fecha: max(0, int(segundos))
        for fecha, segundos in (historial_diario or {}).items()
        if inicio_anio <= fecha <= fecha_actual
    }
    dias[fecha_actual] = max(dias.get(fecha_actual, 0), int(segundos_hoy or 0))

    fecha_cursor = fecha_actual
    if dias.get(fecha_cursor, 0) <= 0:
        fecha_cursor -= timedelta(days=1)

    racha = 0
    while fecha_cursor in dias and dias[fecha_cursor] > 0:
        racha += 1
        fecha_cursor -= timedelta(days=1)
    return racha


def calcular_records_trabajo(
    historial_diario, fecha_actual, segundos_hoy=0, meta_racha_segundos=3 * 3600
):
    """Obtiene los récords de Trabajo del año y sus metas históricas."""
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
        if fecha < FECHA_CAMBIO_META_TRABAJO:
            meta_de_esa_fecha = META_TRABAJO_ANTES_CAMBIO_SEG
        elif fecha < FECHA_META_TRABAJO_4H:
            meta_de_esa_fecha = META_TRABAJO_ENTRE_CAMBIOS_SEG
        elif fecha < FECHA_META_TRABAJO_PROMEDIO_7D:
            meta_de_esa_fecha = META_TRABAJO_DESDE_CAMBIO_SEG
        elif fecha == fecha_actual:
            meta_de_esa_fecha = meta_racha_segundos
        else:
            meta_de_esa_fecha = objetivo_trabajo_promedio_ultimos_7_dias(
                historial_diario, fecha
            )
        if dias[fecha] >= meta_de_esa_fecha:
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


def calcular_records_combinados(
    historial_estudio,
    historial_trabajo,
    fecha_actual,
    segundos_estudio_hoy=0,
    segundos_trabajo_hoy=0,
):
    """Calcula récords anuales de Estudio + Trabajo con metas históricas."""
    inicio_anio = date(fecha_actual.year, 1, 1)
    fechas = {
        fecha
        for historial in (historial_estudio or {}, historial_trabajo or {})
        for fecha in historial
        if inicio_anio <= fecha <= fecha_actual
    }
    fechas.add(fecha_actual)

    dias = {}
    for fecha in fechas:
        segundos_estudio = max(
            0, int((historial_estudio or {}).get(fecha, 0) or 0)
        )
        segundos_trabajo = max(
            0, int((historial_trabajo or {}).get(fecha, 0) or 0)
        )
        dias[fecha] = segundos_estudio + segundos_trabajo

    dias[fecha_actual] = max(
        dias[fecha_actual],
        max(0, int(segundos_estudio_hoy or 0))
        + max(0, int(segundos_trabajo_hoy or 0)),
    )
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
        meta_combinada = (
            objetivo_estudio_para_fecha(fecha)
            + objetivo_trabajo_para_fecha(fecha, historial_trabajo)
        )
        if dias[fecha] >= meta_combinada:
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


def formatear_records(records):
    racha_valor = (
        f'{records["racha_dias"]} día'
        f'{"s" if records["racha_dias"] != 1 else ""}'
        if records["racha_dias"]
        else "—"
    )
    diario_valor = (
        segundos_a_hms(records["diario_segundos"])
        if records["diario_segundos"]
        else "—"
    )
    return racha_valor, diario_valor


def generar_heatmap_html(valores, fechas, palette, maximo_segundos=None):
    """Arma un mapa de 30 días con escala visible o un máximo fijo."""
    valores = list(valores)
    maximo = (
        max((max(0, int(valor or 0)) for valor in valores), default=0)
        if maximo_segundos is None
        else max(1, int(maximo_segundos))
    )
    celdas = []
    for valor, fecha in zip(valores, fechas):
        if valor <= 0:
            nivel = 0
        else:
            proporcion = min(1, valor / maximo) if maximo > 0 else 0
            nivel = min(9, max(3, int(proporcion * 9 + 0.999)))
        etiqueta = f"{fecha:%d/%m/%Y}: {segundos_a_hms(int(valor))}"
        celdas.append(
            f'<div class="heatmap-cell" style="background-color:{palette[nivel]};" '
            f'title="{etiqueta}" aria-label="{etiqueta}"></div>'
        )
    return f"""
        <div style="background:transparent; padding:8px 14px 7px;
                    border-radius:10px; display:flex; flex-direction:column;
                    align-items:center; height:100%;">
            <div class="heatmap-grid">{''.join(celdas)}</div>
        </div>
    """


def segundos_sesion_del_dia(inicio, fin=None):
    """Devuelve sólo los segundos de una sesión que pertenecen a la fecha de fin."""
    if inicio is None:
        return 0
    fin = fin or _argentina_now_global()
    if inicio.tzinfo is None:
        inicio = inicio.replace(tzinfo=fin.tzinfo)
    medianoche = datetime.combine(fin.date(), dt_time(0, 0)).replace(
        tzinfo=fin.tzinfo
    )
    inicio_del_dia = max(inicio, medianoche)
    return max(0, int((fin - inicio_del_dia).total_seconds()))


# Metas y cálculos del temporizador local.
FECHA_CAMBIO_META_ESTUDIO = date(2026, 11, 1)

FECHA_META_ESTUDIO_3H = date(2026, 11, 28)

FECHA_META_ESTUDIO_4H = date(2026, 12, 1)

FECHA_META_ESTUDIO_0H = date(2026, 12, 19)

FECHA_META_ESTUDIO_4H_REACTIVADA = date(2026, 12, 25)

META_ESTUDIO_ANTES_CAMBIO_SEG = 4 * 60 * 60

META_ESTUDIO_ENTRE_CAMBIOS_SEG = 4 * 60 * 60

META_ESTUDIO_DURANTE_3H_SEG = 3 * 60 * 60

META_ESTUDIO_HASTA_CERO_SEG = 4 * 60 * 60

META_ESTUDIO_DESDE_CAMBIO_SEG = 0

META_ESTUDIO_REACTIVADO_SEG = 4 * 60 * 60

FECHA_CAMBIO_META_TRABAJO = date(2026, 11, 22)

FECHA_META_TRABAJO_4H = date(2026, 11, 28)

FECHA_META_TRABAJO_PROMEDIO_7D = date(2026, 12, 25)

META_TRABAJO_ANTES_CAMBIO_SEG = 4 * 60 * 60

META_TRABAJO_ENTRE_CAMBIOS_SEG = 3 * 60 * 60

META_TRABAJO_DESDE_CAMBIO_SEG = 4 * 60 * 60

OBJETIVO_TRABAJO_EXTRACURRICULAR_TOTAL_SEG = 4 * 60 * 60

PLAN_ESTUDIO = {
    "objetivo_estudio_seg": META_ESTUDIO_REACTIVADO_SEG,
    "objetivo_total_seg": META_ESTUDIO_REACTIVADO_SEG,
    "objetivo_trabajo_seg": 0,
    "objetivo_extracurricular_seg": OBJETIVO_TRABAJO_EXTRACURRICULAR_TOTAL_SEG,
    "materias_trabajo": ("Trabajo", "Personal", "Papá"),
    "materias_extracurricular": ("Extracurricular",),
}

def objetivo_estudio_para_fecha(fecha_obj):
    if fecha_obj < FECHA_CAMBIO_META_ESTUDIO:
        return META_ESTUDIO_ANTES_CAMBIO_SEG
    if fecha_obj < FECHA_META_ESTUDIO_3H:
        return META_ESTUDIO_ENTRE_CAMBIOS_SEG
    if fecha_obj < FECHA_META_ESTUDIO_4H:
        return META_ESTUDIO_DURANTE_3H_SEG
    if fecha_obj < FECHA_META_ESTUDIO_0H:
        return META_ESTUDIO_HASTA_CERO_SEG
    if fecha_obj < FECHA_META_ESTUDIO_4H_REACTIVADA:
        return META_ESTUDIO_DESDE_CAMBIO_SEG
    return META_ESTUDIO_REACTIVADO_SEG

def objetivo_trabajo_promedio_ultimos_7_dias(historial_diario, fecha_obj):
    """Promedia siete días completos anteriores a fecha_obj; los faltantes valen cero."""
    historial = historial_diario or {}
    total_segundos = sum(
        max(0, int(historial.get(fecha_obj - timedelta(days=dias_atras), 0) or 0))
        for dias_atras in range(1, 8)
    )
    return int(round(total_segundos / 7))

def objetivo_trabajo_para_fecha(fecha_obj, historial_diario=None):
    if fecha_obj < FECHA_CAMBIO_META_TRABAJO:
        return META_TRABAJO_ANTES_CAMBIO_SEG
    if fecha_obj < FECHA_META_TRABAJO_4H:
        return META_TRABAJO_ENTRE_CAMBIOS_SEG
    if fecha_obj < FECHA_META_TRABAJO_PROMEDIO_7D:
        return META_TRABAJO_DESDE_CAMBIO_SEG
    return objetivo_trabajo_promedio_ultimos_7_dias(historial_diario, fecha_obj)

def formato_duracion_markdown(segundos):
    """Representa una duración de forma legible y exacta para el registro."""
    segundos = max(0, int(segundos or 0))
    return segundos_a_hms(segundos)

def obtener_materias_trabajo(plan=None):
    """Devuelve las categorías registrables que forman el bloque Trabajo."""
    plan = plan or PLAN_ESTUDIO
    # Conserva compatibilidad con registros creados antes de separar Trabajo.
    return tuple(plan.get("materias_trabajo", (plan.get("materia_trabajo", "Trabajo"),)))

def obtener_materias_extracurricular(plan=None):
    plan = plan or PLAN_ESTUDIO
    return tuple(plan.get("materias_extracurricular", ("Extracurricular",)))

def categoria_materia(materia, plan=None):
    if materia in set(obtener_materias_trabajo(plan)):
        return "Trabajo"
    if materia in set(obtener_materias_extracurricular(plan)):
        return "Extracurricular"
    return "Estudio"

def obtener_materias_estudio(plan=None, materias_disponibles=None):
    """Devuelve todas las materias que forman el bloque de estudio."""
    plan = plan or PLAN_ESTUDIO
    if materias_disponibles is None:
        materias_disponibles = plan.get(
            "materias_disponibles", MATERIAS_ORDEN_REGISTRO
        )

    materias_excluidas = set(obtener_materias_trabajo(plan)) | set(
        obtener_materias_extracurricular(plan)
    )
    return tuple(
        materia
        for materia in materias_disponibles
        if materia not in materias_excluidas
    )

def calcular_resumen_plan(tiempos_segundos, plan=None):
    """Calcula el avance del plan sin mutar los tiempos por materia."""
    plan = plan or PLAN_ESTUDIO
    estudio = sum(
        int(tiempos_segundos.get(materia, 0))
        for materia in obtener_materias_estudio(plan)
    )
    materias_trabajo = obtener_materias_trabajo(plan)
    materias_extra = obtener_materias_extracurricular(plan)
    objetivo_estudio = plan.get(
        "objetivo_estudio_seg", plan.get("objetivo_total_seg", 0)
    )
    return {
        "estudio_seg": estudio,
        "trabajo_seg": sum(
            int(tiempos_segundos.get(materia, 0))
            for materia in materias_trabajo
        ),
        "extracurricular_seg": sum(
            int(tiempos_segundos.get(materia, 0))
            for materia in materias_extra
        ),
        "total_plan_seg": estudio,
        "objetivo_estudio_seg": objetivo_estudio,
        "objetivo_total_seg": objetivo_estudio,
        "objetivo_trabajo_seg": plan.get("objetivo_trabajo_seg", 0),
        "objetivo_extracurricular_seg": plan.get("objetivo_extracurricular_seg", 4 * 60 * 60),
    }



def main():
    if st.session_state.get("clear_cache_estudio", False):
        cargar_datos_unificados.clear()
        st.session_state["clear_cache_estudio"] = False

    if st.session_state.pop("_do_rerun", False):
        st.rerun()

    error = st.session_state.pop("error_cambio_materia", None)
    if error:
        st.error(error)

    usuario = st.session_state.get("usuario_seleccionado")
    if usuario not in {"Facundo", "Iván"}:
        st.error("Elegí un usuario para abrir el temporizador.")
        st.stop()

    ahora = _argentina_now_global()
    hoy_str = ahora.strftime("%Y-%m-%d")
    datos_globales = cargar_datos_unificados(hoy_str, usuario)
    cfg = get_day_config(ahora.date())
    usuarios = cfg["USERS"]
    datos = datos_globales["users_data"]
    otro_usuario = "Iván" if usuario == "Facundo" else "Facundo"

    def actividad_actual(nombre_usuario):
        activas = []
        for materia, marca in datos[nombre_usuario]["estado"].items():
            if not str(marca or "").strip():
                continue
            try:
                activas.append((materia, parse_datetime(marca)))
            except Exception:
                continue
        return max(activas, key=lambda item: item[1]) if activas else (None, None)

    materia_actual, inicio_actual = actividad_actual(usuario)
    materia_otro, inicio_otro = actividad_actual(otro_usuario)
    activa = materia_actual is not None and inicio_actual is not None
    otro_activo = materia_otro is not None and inicio_otro is not None
    categoria_actual = (
        categoria_materia(materia_actual)
        if activa else None
    )

    tiempos_activos = {}
    if activa:
        tiempos_activos[materia_actual] = segundos_sesion_del_dia(inicio_actual, ahora)

    historial_estudio = datos_globales["historial_diario"]
    historial_trabajo = datos_globales["historial_trabajo_diario"]
    historial_extra = datos_globales["historial_extracurricular_diario"]
    objetivos_estudio = (
        objetivo_estudio_para_fecha(ahora.date())
        if usuario == "Facundo"
        else max(0, int(round(datos_globales["objs"].get("Iván", 0) * 60)))
    )
    objetivo_trabajo = (
        objetivo_trabajo_para_fecha(ahora.date(), datos_globales["historial_trabajo_facu"])
        if usuario == "Facundo" else 0
    )
    objetivo_extra = (
        max(0, OBJETIVO_TRABAJO_EXTRACURRICULAR_TOTAL_SEG - objetivo_trabajo)
        if usuario == "Facundo" else 0
    )
    materias_disponibles = tuple(usuarios[usuario].keys())
    plan = {
        **PLAN_ESTUDIO,
        "objetivo_estudio_seg": objetivos_estudio,
        "objetivo_total_seg": objetivos_estudio,
        "objetivo_trabajo_seg": objetivo_trabajo,
        "objetivo_extracurricular_seg": objetivo_extra,
        "materias_disponibles": materias_disponibles,
        "materias_extracurricular": tuple(
            m for m in obtener_materias_extracurricular(PLAN_ESTUDIO)
            if m in materias_disponibles
        ),
    }
    tiene_extracurricular = bool(plan["materias_extracurricular"])

    tiempos_hoy = {
        materia: hms_a_segundos(datos[usuario]["tiempos"].get(materia, "00:00:00"))
        + max(0, int(tiempos_activos.get(materia, 0)))
        for materia in materias_disponibles
    }
    resumen = calcular_resumen_plan(tiempos_hoy, plan)
    total_hms = segundos_a_hms(
        resumen["estudio_seg"] + resumen["trabajo_seg"] + resumen["extracurricular_seg"]
    )

    if activa and otro_activo:
        color = "#00b0ff"
        color_rgba = "rgba(0, 176, 255, 0.2)"
        emoji = "🔵"
        palette = {
            0: "#161b22", 1: "#041629", 2: "#062240", 3: "#082d56",
            4: "#0a396d", 5: "#00487d", 6: "#005c9e", 7: "#0070c0",
            8: "#008df5", 9: "#00b0ff",
        }
    elif activa:
        color = "#00e676"
        color_rgba = "rgba(0, 230, 118, 0.2)"
        emoji = "🟢"
        palette = {
            0: "#161b22", 1: "#051f11", 2: "#08331b", 3: "#0a4726",
            4: "#0a592e", 5: "#0c6e39", 6: "#0e8544", 7: "#119c50",
            8: "#18ba62", 9: "#00e676",
        }
    else:
        color = "#9aa0a6"
        color_rgba = "rgba(154, 160, 166, 0.18)"
        emoji = "⚪"
        palette = {
            0: "#161b22", 1: "#292d33", 2: "#363b43", 3: "#444a53",
            4: "#535a64", 5: "#626a75", 6: "#727a85", 7: "#828a95",
            8: "#8d959f", 9: "#9aa0a6",
        }

    estudio_pct = (
        min(resumen["estudio_seg"] / max(1, objetivos_estudio), 1.0) * 100
        if objetivos_estudio > 0 else 0
    )
    trabajo_pct = (
        min(resumen["trabajo_seg"] / max(1, objetivo_trabajo), 1.0) * 100
        if objetivo_trabajo > 0 else 0
    )
    extra_pct = (
        min(resumen["extracurricular_seg"] / max(1, objetivo_extra), 1.0) * 100
        if objetivo_extra > 0 else 0
    )

    if objetivos_estudio > 0 and resumen["estudio_seg"] >= objetivos_estudio:
        color = "#ff9800"
        color_rgba = "rgba(255, 152, 0, 0.2)"
        emoji = "🟠"
        palette = {
            0: "#161b22", 1: "#291600", 2: "#402200", 3: "#562d00",
            4: "#6e3a00", 5: "#854600", 6: "#9e5300", 7: "#b86100",
            8: "#d97400", 9: "#ff9800",
        }
    cargar_estilos(color, color_rgba)

    tiempo_otro_total = ""
    tiempo_otro_hoy = ""
    texto_otro = ""
    detalle_otro = ""
    if otro_activo:
        segundos_total = max(0, int((ahora - inicio_otro).total_seconds()))
        segundos_hoy = hms_a_segundos(
            datos[otro_usuario]["tiempos"].get(materia_otro, "00:00:00")
        ) + segundos_sesion_del_dia(inicio_otro, ahora)
        tiempo_otro_total = segundos_a_hms(segundos_total)
        tiempo_otro_hoy = segundos_a_hms(segundos_hoy)
        categoria_otro = usuarios[otro_usuario].get(materia_otro, {}).get("categoria", "Estudio")
        texto_otro = "está trabajando" if categoria_otro == "Trabajo" else "está estudiando"
        if categoria_otro != "Trabajo":
            detalle_otro = f" · {html_escape(materia_otro)}"

    tiempos_7_dias = dict(datos_globales["tiempos_ultimos_7_dias"].get(usuario, {}))
    for materia, segundos in tiempos_activos.items():
        tiempos_7_dias[materia] = tiempos_7_dias.get(materia, 0) + segundos
    materias_ordenadas = sorted(
        materias_disponibles, key=lambda m: tiempos_7_dias.get(m, 0), reverse=True
    )
    materias_por_opcion = {"Apagado": None, **{materia: materia for materia in materias_ordenadas}}
    opciones_slider = list(materias_por_opcion)
    seleccion_slider = materia_actual if materia_actual in materias_por_opcion.values() else "Apagado"

    fecha_inicio_heatmap = ahora.date() - timedelta(days=29)
    fechas_heatmap = [fecha_inicio_heatmap + timedelta(days=i) for i in range(30)]
    valores_estudio = list(datos_globales["hist_facu"])
    valores_trabajo = list(datos_globales["hist_trabajo"])
    valores_extra = list(datos_globales["hist_extracurricular"])
    if valores_estudio:
        valores_estudio[-1] = resumen["estudio_seg"]
    if valores_trabajo:
        valores_trabajo[-1] = resumen["trabajo_seg"]
    if valores_extra:
        valores_extra[-1] = resumen["extracurricular_seg"]
    valores_combinados = [
        int(valores_estudio[i] if i < len(valores_estudio) else 0)
        + int(valores_trabajo[i] if i < len(valores_trabajo) else 0)
        + int(valores_extra[i] if i < len(valores_extra) else 0)
        for i in range(30)
    ]
    valores_trabajo_extra = [
        int(valores_trabajo[i] if i < len(valores_trabajo) else 0)
        + int(valores_extra[i] if i < len(valores_extra) else 0)
        for i in range(30)
    ]

    estudio_records = calcular_records_estudio(
        historial_estudio, ahora.date(), resumen["estudio_seg"], objetivos_estudio
    )
    trabajo_records = calcular_records_trabajo(
        historial_trabajo, ahora.date(), resumen["trabajo_seg"], objetivo_trabajo
    ) if usuario == "Facundo" else calcular_records_trabajo({}, ahora.date())
    combinados_records = calcular_records_combinados(
        historial_estudio, historial_trabajo, ahora.date(),
        resumen["estudio_seg"], resumen["trabajo_seg"],
    )
    estudio_racha, estudio_diario = formatear_records(estudio_records)
    trabajo_racha, trabajo_diario = formatear_records(trabajo_records)
    combinado_racha, combinado_diario = formatear_records(combinados_records)

    objetivos_por_categoria = {
        "Estudio": (objetivos_estudio, resumen["estudio_seg"]),
        "Trabajo": (objetivo_trabajo, resumen["trabajo_seg"]),
        "Extracurricular": (objetivo_extra, resumen["extracurricular_seg"]),
    }
    categoria_activa = categoria_actual if activa else None
    estimaciones = []
    if categoria_activa:
        orden = [categoria_activa] + [
            categoria for categoria in ("Estudio", "Trabajo", "Extracurricular")
            if categoria != categoria_activa
        ]
        acumulados = 0
        for categoria in orden:
            objetivo, completado = objetivos_por_categoria[categoria]
            if objetivo <= 0:
                continue
            restante = max(0, objetivo - completado)
            acumulados += restante
            if restante == 0:
                estimaciones.append(f"{categoria} completado")
            else:
                hora = ahora + timedelta(seconds=acumulados)
                estimaciones.append(f"{categoria} a las {hora:%H:%M}")
    hora_fin_texto = ". ".join(estimaciones)
    if hora_fin_texto:
        hora_fin_texto += "."

    def barra_categoria(nombre, completado, objetivo, porcentaje):
        if objetivo <= 0:
            return ""
        return (
            '<div class="plan-progress-row"><div class="plan-progress-header">'
            f'<span class="plan-progress-label">{nombre}</span>'
            f'<span class="plan-progress-meta">{segundos_a_hms(completado)} / {segundos_a_hms(objetivo)}</span>'
            '</div><div class="plan-progress-track">'
            f'<div class="plan-progress-fill progress-light-sweep" style="width:{porcentaje}%; background-color:{color};"></div>'
            '</div></div>'
        )

    barra_estudio = barra_categoria("Estudio", resumen["estudio_seg"], objetivos_estudio, estudio_pct)
    barra_trabajo = barra_categoria("Trabajo", resumen["trabajo_seg"], objetivo_trabajo, trabajo_pct)
    barra_extra = barra_categoria("Extracurricular", resumen["extracurricular_seg"], objetivo_extra, extra_pct)

    with st.container(key="vista_temporizador"):
        st.markdown(
            f'<div class="timer-summary-card"><div class="total-time-row">'
            f'<div class="total-time-value">{total_hms}</div></div>'
            f'{barra_estudio}{barra_trabajo}{barra_extra}'
            f'<div class="timer-estimate">{html_escape(hora_fin_texto)}</div></div>',
            unsafe_allow_html=True,
        )
        if activa:
            st.markdown(generar_particulas(color, 60), unsafe_allow_html=True)

        vista_combinada = st.checkbox(
            "Mapa de calor combinado", key="selector_mapa_calor", value=True,
            label_visibility="collapsed",
        )
        if vista_combinada:
            if usuario == "Facundo":
                col_estudio, col_trabajo_extra = st.columns(2, gap="small")
                with col_estudio:
                    st.markdown(
                        generar_heatmap_html(
                            valores_estudio, fechas_heatmap, palette,
                            maximo_segundos=4 * 60 * 60,
                        ),
                        unsafe_allow_html=True,
                    )
                with col_trabajo_extra:
                    st.markdown(
                        generar_heatmap_html(
                            valores_trabajo_extra, fechas_heatmap, palette,
                            maximo_segundos=4 * 60 * 60,
                        ),
                        unsafe_allow_html=True,
                    )
            else:
                st.markdown(
                    generar_heatmap_html(valores_combinados, fechas_heatmap, palette),
                    unsafe_allow_html=True,
                )
            st.markdown(
                f'<div class="record-grid record-grid-combined"><div class="record-card">'
                f'<div class="record-summary" style="color:{color};">'
                f'<span>{combinado_racha}</span><span>|</span><span>{combinado_diario}</span>'
                '</div></div></div>',
                unsafe_allow_html=True,
            )
        else:
            if usuario == "Facundo":
                col_estudio, col_trabajo = st.columns(2, gap="small")
                with col_estudio:
                    st.markdown(generar_heatmap_html(valores_estudio, fechas_heatmap, palette), unsafe_allow_html=True)
                with col_trabajo:
                    st.markdown(generar_heatmap_html(valores_trabajo, fechas_heatmap, palette), unsafe_allow_html=True)
            else:
                st.markdown(generar_heatmap_html(valores_estudio, fechas_heatmap, palette), unsafe_allow_html=True)
            st.markdown(
                f'<div class="record-grid"><div class="record-card">'
                f'<div class="record-summary" style="color:{color};"><span>{estudio_racha}</span>'
                f'<span>|</span><span>{estudio_diario}</span></div></div>'
                + (f'<div class="record-card"><div class="record-summary" style="color:{color};">'
                   f'<span>{trabajo_racha}</span><span>|</span><span>{trabajo_diario}</span>'
                   '</div></div>' if usuario == "Facundo" else "")
                + '</div>', unsafe_allow_html=True,
            )

        if otro_activo:
            st.markdown(
                f'<div class="other-user-card" style="border-left-color:{color};">'
                f'<strong>{html_escape(otro_usuario)} {texto_otro}</strong>{detalle_otro}'
                f'<span> hace {tiempo_otro_total} · hoy {tiempo_otro_hoy}</span></div>',
                unsafe_allow_html=True,
            )

        st.session_state["selector_materia_rapido"] = seleccion_slider
        indice_slider = opciones_slider.index(seleccion_slider)
        progreso_slider = round(indice_slider * 100 / (len(opciones_slider) - 1)) if len(opciones_slider) > 1 else 0
        st.markdown(
            f'<style>div[data-testid="stSlider"] .react-aria-SliderTrack > :first-child,'
            f'div[data-testid="stSlider"] [class*="e23vpic5"] {{background:linear-gradient(to right,#454545 0%,{color} 0%,{color} {progreso_slider}%,#454545 {progreso_slider}%) !important;height:10px !important;border-radius:999px !important;}}</style>',
            unsafe_allow_html=True,
        )
        st.select_slider(
            "Materia", options=opciones_slider, key="selector_materia_rapido",
            label_visibility="collapsed", on_change=seleccionar_materia_rapida_callback,
            args=(usuario, materias_por_opcion),
        )

        mensaje = st.secrets.get("facundo_md", "") if usuario == "Facundo" else st.secrets.get("ivan_md", "")
        if mensaje:
            st.markdown(f'<div class="timer-message">{markdown.markdown(mensaje)}</div>', unsafe_allow_html=True)

