import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime, timedelta, time as dt_time
import pytz
import re
import unicodedata
import uuid
import qrcode
from io import BytesIO
from urllib.parse import urlencode

# ==========================================
# CONFIGURACIÓN GENERAL
# ==========================================
st.set_page_config(
    page_title="UR V - Asistencia Adicionales",
    page_icon="👮‍♂️",
    layout="centered",
    initial_sidebar_state="collapsed",
    menu_items={}
)

SHEET_ID = "1Os5oqK38xsFieNL8SXOd2f-dJlt3TMAmQ2YiHnw9uNk"
TZ_ARG = pytz.timezone("America/Argentina/Buenos_Aires")

REPARTICIONES = [
    "ANSES",
    "BANCO RIOJA",
    "BANCO NACION",
    "PANELES RUTA 79",
    "PANELES RUTA 38",
    "TAMBO"
]

HEADERS_ACCESO = [
    "APELLIDO Y NOMBRES",
    "DNI",
    "JERARQUIA",
    "DEPENDENCIA",
    "SERV.",
    "REPARTICION",
    "FECHA_INGRESO",
    "HORA_INGRESO",
    "FECHA_EGRESO",
    "HORA_EGRESO",
    "EFECTIVO_DESIGNADO",
    "ESTADO_CRUCE",
    "ID_REGISTRO",
    "REGISTRO_INGRESO",
    "REGISTRO_EGRESO"
]

# ==========================================
# ESTILOS VISUALES
# ==========================================
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        font-size: 14px;
    }
    .stApp { background-color: #f4f7f9; }

    /* ---------- OCULTAR CHROME DE STREAMLIT ---------- */
    #MainMenu { visibility: hidden; }
    header[data-testid="stHeader"] { display: none; }
    footer { visibility: hidden; }
    div[data-testid="stToolbar"] { display: none; }
    div[data-testid="stDecoration"] { display: none; }
    div[data-testid="stStatusWidget"] { display: none; }
    div[data-testid="stSpinner"] { display: none !important; }

    /* ---------- CONTENEDOR TIPO WEB ---------- */
    .block-container {
        padding-top: 0.5rem !important;
        padding-bottom: 2rem !important;
        max-width: 720px !important;
        margin: 0 auto !important;
    }

    /* ---------- ENCABEZADO INSTITUCIONAL STICKY ---------- */
    .header-container {
        background: linear-gradient(135deg, #001f3f 0%, #003366 100%);
        color: white;
        padding: 1.2rem 1.4rem;
        border-radius: 0 0 14px 14px;
        text-align: center;
        margin: -0.5rem -1rem 1.3rem -1rem;
        box-shadow: 0 8px 18px rgba(0,31,63,0.26);
        border-bottom: 5px solid #D4AF37;
        position: sticky;
        top: 0;
        z-index: 999;
    }
    .header-inst {
        font-size: 1.35rem;
        font-weight: 800;
        letter-spacing: 1px;
        text-transform: uppercase;
        line-height: 1.25;
    }
    .header-sub {
        font-size: 0.95rem;
        font-weight: 600;
        color: #e2e8f0;
        margin-top: 6px;
        letter-spacing: 0.4px;
    }
    .badge-inst {
        background: rgba(212, 175, 55, 0.22);
        border: 1.5px solid #D4AF37;
        display: inline-block;
        padding: 4px 14px;
        border-radius: 16px;
        font-size: 0.78rem;
        font-weight: 700;
        color: #FFD700;
        letter-spacing: 1px;
        margin-top: 8px;
    }

    h1, h2, h3, h4 {
        color: #002060 !important;
        font-weight: 700 !important;
    }

    .sec-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #002060;
        margin: 1.2rem 0 0.6rem 0;
        padding-bottom: 6px;
        border-bottom: 2px solid #e2e8f0;
    }
    .sep {
        border: none;
        border-top: 1px solid #e2e8f0;
        margin: 1.2rem 0;
    }

    .welcome-card {
        background: #ffffff;
        border-radius: 12px;
        padding: 14px 16px;
        border-left: 5px solid #D4AF37;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        margin-bottom: 1rem;
        color: #1e293b;
        line-height: 1.5;
    }
    .welcome-title {
        font-size: 0.95rem;
        font-weight: 700;
        color: #002060;
        margin-bottom: 6px;
    }
    .steps-list {
        margin: 6px 0 0 0;
        padding-left: 18px;
        font-size: 0.88rem;
        color: #334155;
    }

    .kpi-card {
        background: white;
        border-radius: 10px;
        padding: 12px 10px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.07);
        border-left: 4px solid #002060;
        text-align: center;
        display: flex;
        flex-direction: column;
        justify-content: center;
        height: 82px;
        margin-bottom: 8px;
    }
    .kpi-title {
        font-size: 0.65rem;
        color: #64748b;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.4px;
    }
    .kpi-value {
        font-size: 1.25rem;
        font-weight: 800;
        color: #002060;
        margin-top: 4px;
    }
    .kpi-alert { border-left-color: #d9534f; }
    .kpi-alert .kpi-value { color: #d9534f; }

    input, textarea, select {
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
    }

    /* ---------- INPUTS FECHA/HORA SIN ÍCONO NATIVO ---------- */
    div[data-testid="stDateInput"] svg,
    div[data-testid="stTimeInput"] svg { display: none !important; }
    div[data-testid="stDateInput"] input,
    div[data-testid="stTimeInput"] input {
        background: #fff !important;
        border: 2px solid #cbd5e1 !important;
        border-radius: 10px !important;
        font-weight: 700 !important;
        color: #002060 !important;
        text-align: center !important;
        min-height: 50px !important;
        font-size: 1.2rem !important;
    }
    div[data-testid="stDateInput"] input:disabled,
    div[data-testid="stTimeInput"] input:disabled {
        background: #e2e8f0 !important;
        color: #475569 !important;
        border-color: #cbd5e1 !important;
        cursor: not-allowed !important;
    }
    .fecha-hora-wrap label p {
        font-size: 1rem !important;
        font-weight: 700 !important;
        color: #002060 !important;
    }

    /* ---------- BOTONES GRANDES CON EFECTO 3D ---------- */
    .stButton > button, div.stFormSubmitButton > button {
        width: 100% !important;
        min-height: 56px !important;
        border-radius: 12px !important;
        font-weight: 700 !important;
        font-size: 1.02rem !important;
        letter-spacing: 0.3px !important;
        background: linear-gradient(180deg, #003380 0%, #002060 100%) !important;
        color: #ffffff !important;
        border: 1px solid #001540 !important;
        border-bottom: 5px solid #001133 !important;
        padding: 0.85rem 1rem !important;
        box-shadow: 0 5px 10px rgba(0, 20, 60, 0.25), inset 0 1px 0 rgba(255, 255, 255, 0.22) !important;
        transition: all 0.12s ease !important;
        margin-bottom: 0.55rem !important;
    }
    .stButton > button:hover, div.stFormSubmitButton > button:hover {
        background: linear-gradient(180deg, #0040a0 0%, #002a7a 100%) !important;
        transform: translateY(-1px) !important;
        box-shadow: 0 7px 14px rgba(0, 20, 60, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.28) !important;
    }
    .stButton > button:active, div.stFormSubmitButton > button:active {
        transform: translateY(3px) !important;
        border-bottom: 2px solid #001133 !important;
        box-shadow: 0 2px 4px rgba(0, 20, 60, 0.22) !important;
    }
    .stButton > button:disabled {
        background: #cbd5e1 !important;
        color: #64748b !important;
        border: 1px solid #94a3b8 !important;
        border-bottom: 3px solid #94a3b8 !important;
        box-shadow: none !important;
        cursor: not-allowed !important;
        transform: none !important;
    }

    /* ---------- MOSAICO 2x3 CON st.columns + CSS ---------- */
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-rep_"]),
    div[data-testid="stHorizontalBlock"]:has(button[class*="st-key-rep_"]) {
        display: grid !important;
        grid-template-columns: repeat(3, 1fr) !important;
        gap: 10px !important;
        width: 100% !important;
    }
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-rep_"]) > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-rep_"]) > div[data-testid="stColumn"],
    div[data-testid="stHorizontalBlock"]:has(button[class*="st-key-rep_"]) > div[data-testid="column"],
    div[data-testid="stHorizontalBlock"]:has(button[class*="st-key-rep_"]) > div[data-testid="stColumn"] {
        width: 100% !important;
        min-width: 0 !important;
        flex: unset !important;
    }
    div[class*="st-key-rep_"] .stButton > button,
    div[class*="st-key-rep_"] button,
    button[class*="st-key-rep_"] {
        width: 100% !important;
        min-height: 112px !important;
        font-size: 1.05rem !important;
        font-weight: 800 !important;
        border-radius: 14px !important;
        padding: 0.9rem 0.45rem !important;
        border-bottom: 6px solid #001133 !important;
        margin-bottom: 0.6rem !important;
        white-space: normal !important;
        line-height: 1.2 !important;
    }

    /* ---------- BOTÓN DISCRETO PARA ACCESO ADMIN ---------- */
    .admin-btn-wrap .stButton > button {
        min-height: 36px !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        background: #e2e8f0 !important;
        color: #475569 !important;
        border: 1px solid #cbd5e1 !important;
        border-bottom: 3px solid #94a3b8 !important;
        padding: 0.35rem 0.6rem !important;
        box-shadow: none !important;
    }
    .admin-btn-wrap .stButton > button:hover {
        background: #cbd5e1 !important;
        color: #1e293b !important;
    }

    /* ---------- CAJAS DE MENSAJE UNIFICADAS ---------- */
    .ok-box {
        background: #ffffff;
        border-left: 5px solid #28a745;
        padding: 14px 16px;
        border-radius: 10px;
        box-shadow: 0 3px 8px rgba(0,0,0,0.06);
        color: #1e7e34;
        font-weight: 700;
        text-align: center;
        margin: 12px 0;
        font-size: 1rem;
    }
    .info-box {
        background: #fffbeb;
        border: 1px solid #fde68a;
        border-left: 5px solid #d97706;
        padding: 14px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.95rem;
        line-height: 1.45;
        color: #1e293b;
    }
    .warn-box {
        background: #fff7ed;
        border: 1px solid #fed7aa;
        border-left: 5px solid #ea580c;
        padding: 14px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.95rem;
        line-height: 1.45;
        color: #7c2d12;
        font-weight: 600;
    }
    .error-box {
        background: #fef2f2;
        border: 1px solid #fecaca;
        border-left: 5px solid #dc2626;
        padding: 14px 16px;
        border-radius: 10px;
        margin: 10px 0;
        font-size: 0.95rem;
        line-height: 1.45;
        color: #7f1d1d;
        font-weight: 600;
    }

    /* ---------- BANNER USUARIO CON AVATAR ---------- */
    .user-bar {
        display: flex;
        align-items: center;
        gap: 12px;
        background: linear-gradient(135deg, #003366 0%, #002060 100%);
        color: #fff;
        padding: 14px 16px;
        border-radius: 12px;
        border-left: 5px solid #D4AF37;
        margin-bottom: 14px;
        box-shadow: 0 5px 12px rgba(0,32,96,0.24);
    }
    .avatar {
        width: 48px;
        height: 48px;
        border-radius: 50%;
        background: rgba(212,175,55,0.25);
        border: 2px solid #D4AF37;
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: 800;
        font-size: 1.1rem;
        color: #FFD700;
        flex-shrink: 0;
    }
    .user-name { font-weight: 800; font-size: 1.05rem; line-height: 1.2; }
    .user-dep { font-size: 0.85rem; color: #e2e8f0; margin-top: 2px; }

    /* ---------- TABLA ADMIN CON SOMBRA ---------- */
    div[data-testid="stDataFrame"] {
        border-radius: 12px;
        overflow: hidden;
        box-shadow: 0 3px 10px rgba(0,0,0,0.06);
        border: 1px solid #e2e8f0;
    }

    /* ---------- FOOTER INSTITUCIONAL ---------- */
    .footer-inst {
        text-align: center;
        padding: 1.2rem 0 0.5rem;
        margin-top: 2rem;
        border-top: 1px solid #e2e8f0;
        color: #64748b;
        font-size: 0.8rem;
    }
    .footer-sub { font-size: 0.72rem; margin-top: 2px; }

    /* ---------- TRANSICIÓN FADE-IN ---------- */
    .block-container > div {
        animation: fadeIn 0.18s ease-out;
    }
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(4px); }
        to { opacity: 1; transform: translateY(0); }
    }

    /* ---------- RESPONSIVE ---------- */
    @media (max-width: 640px) {
        .header-inst { font-size: 1.05rem; }
        .header-sub { font-size: 0.8rem; }
        .badge-inst { font-size: 0.7rem; padding: 3px 10px; }
        div[data-testid="stHorizontalBlock"]:has(div[class*="st-key-rep_"]),
        div[data-testid="stHorizontalBlock"]:has(button[class*="st-key-rep_"]) {
            gap: 8px !important;
        }
        div[class*="st-key-rep_"] .stButton > button,
        div[class*="st-key-rep_"] button,
        button[class*="st-key-rep_"] {
            min-height: 92px !important;
            font-size: 0.85rem !important;
            padding: 0.65rem 0.3rem !important;
        }
        .user-bar { padding: 12px; }
        .avatar { width: 42px; height: 42px; font-size: 1rem; }
        .user-name { font-size: 0.95rem; }
        .sec-title { font-size: 1.05rem; }
        .stButton > button { min-height: 52px !important; }
    }
    </style>

    <div class="header-container">
        <div class="header-inst">👮‍♂️ POLICÍA DE LA PROVINCIA DE LA RIOJA</div>
        <div class="header-sub">UNIDAD REGIONAL QUINTA — ASISTENCIA ADICIONALES</div>
        <div class="badge-inst">REGISTRO DE INGRESO Y EGRESO</div>
    </div>
""", unsafe_allow_html=True)

# ==========================================
# HELPERS DE UI
# ==========================================
def seccion(titulo, icono=""):
    st.markdown(f'<h2 class="sec-title">{icono} {titulo}</h2>', unsafe_allow_html=True)

def separador():
    st.markdown('<hr class="sep">', unsafe_allow_html=True)

def msg_ok(texto):
    st.markdown(f'<div class="ok-box">✅ {texto}</div>', unsafe_allow_html=True)

def msg_info(texto):
    st.markdown(f'<div class="info-box">ℹ️ {texto}</div>', unsafe_allow_html=True)

def msg_warn(texto):
    st.markdown(f'<div class="warn-box">⚠️ {texto}</div>', unsafe_allow_html=True)

def msg_error(texto):
    st.markdown(f'<div class="error-box">❌ {texto}</div>', unsafe_allow_html=True)

def iniciales(nombre):
    partes = [p for p in str(nombre).split() if p]
    if not partes:
        return "??"
    if len(partes) == 1:
        return partes[0][:2].upper()
    return (partes[0][0] + partes[1][0]).upper()

def footer():
    st.markdown("""
        <div class="footer-inst">
            <div>Policía de la Provincia de La Rioja — UR V</div>
            <div class="footer-sub">Sistema de Asistencia Adicionales · v1.0</div>
        </div>
    """, unsafe_allow_html=True)

# ==========================================
# UTILIDADES
# ==========================================
def now_arg():
    return datetime.now(TZ_ARG)

def limpiar_dni(valor):
    return re.sub(r"\D", "", str(valor or ""))

def normalizar_texto(texto):
    if not texto:
        return ""
    s = str(texto).strip().upper()
    s = "".join(
        c for c in unicodedata.normalize("NFD", s)
        if unicodedata.category(c) != "Mn"
    )
    s = re.sub(r"\s+", " ", s)
    return s

def generar_qr_bytes(url: str) -> bytes:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=3,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#002060", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()

def calcular_servicios(dt_inicio, dt_fin):
    diff_min = (dt_fin - dt_inicio).total_seconds() / 60.0
    if diff_min <= 0:
        return 1
    if diff_min <= 270:
        return 1
    extra = diff_min - 270
    return 1 + int((extra - 1) // 240) + 1

def parsear_rango_horario(fecha_str, horario_str):
    try:
        partes = re.findall(r"(\d{1,2}:\d{2})", str(horario_str))
        if len(partes) < 2:
            return None, None
        dt_fecha = datetime.strptime(str(fecha_str).strip(), "%d/%m/%Y")
        h_ini = datetime.strptime(partes[0], "%H:%M").time()
        h_fin = datetime.strptime(partes[1], "%H:%M").time()
        dt_ini = TZ_ARG.localize(datetime.combine(dt_fecha.date(), h_ini))
        dt_fin = TZ_ARG.localize(datetime.combine(dt_fecha.date(), h_fin))
        if dt_fin <= dt_ini:
            dt_fin += timedelta(days=1)
        return dt_ini, dt_fin
    except Exception:
        return None, None

def hora_en_franja(hora_actual_t, h_ini_str, h_fin_str):
    try:
        t_ini = datetime.strptime(h_ini_str.strip(), "%H:%M").time()
        t_fin = datetime.strptime(h_fin_str.strip(), "%H:%M").time()
        if t_ini <= t_fin:
            return t_ini <= hora_actual_t <= t_fin
        else:
            return hora_actual_t >= t_ini or hora_actual_t <= t_fin
    except Exception:
        return False

def mapear_reparticion_servicio(rep_sheet, rep_boton):
    rs = normalizar_texto(rep_sheet)
    rb = normalizar_texto(rep_boton)
    if rs == rb:
        return True
    if "PANELES" in rb and "PANELES" in rs:
        if "38" in rb and "38" in rs:
            return True
        if "79" in rb and ("79" in rs or ("38" not in rs)):
            return True
    if "RIOJA" in rb and "RIOJA" in rs:
        return True
    if "NACION" in rb and "NACION" in rs:
        return True
    return False

def detectar_superposicion_mismo_efectivo(df_acc, dni, dt_nuevo_ini):
    if df_acc.empty:
        return None
    filas_dni = df_acc[df_acc["DNI"] == dni]
    for _, row in filas_dni.iterrows():
        f_ing = str(row["FECHA_INGRESO"]).strip()
        h_ing = str(row["HORA_INGRESO"]).strip()
        f_egr = str(row["FECHA_EGRESO"]).strip()
        h_egr = str(row["HORA_EGRESO"]).strip()
        if not f_ing or not h_ing:
            continue
        try:
            dt_ini_reg = TZ_ARG.localize(datetime.strptime(f"{f_ing} {h_ing}", "%d/%m/%Y %H:%M"))
        except Exception:
            continue
        if f_egr and h_egr:
            try:
                dt_fin_reg = TZ_ARG.localize(datetime.strptime(f"{f_egr} {h_egr}", "%d/%m/%Y %H:%M"))
                if dt_fin_reg < dt_ini_reg:
                    dt_fin_reg += timedelta(days=1)
            except Exception:
                dt_fin_reg = dt_ini_reg + timedelta(hours=4)
            if dt_ini_reg <= dt_nuevo_ini < dt_fin_reg:
                return f"{row['REPARTICION']} ({f_ing} {h_ing} a {f_egr} {h_egr})"
        else:
            return f"{row['REPARTICION']} (turno abierto desde {f_ing} {h_ing})"
    return None

# ==========================================
# CONEXIÓN A GOOGLE SHEETS
# ==========================================
@st.cache_resource
def get_gs_client():
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    creds_info = dict(st.secrets["gcp_service_account"])
    creds = Credentials.from_service_account_info(creds_info, scopes=scopes)
    return gspread.authorize(creds)

@st.cache_resource
def get_spreadsheet():
    return get_gs_client().open_by_key(SHEET_ID)

def get_ws_acceso():
    return get_spreadsheet().worksheet("Acceso")

def asegurar_headers_acceso(ws_acceso):
    valores = ws_acceso.get_all_values()
    if not valores or valores[0][:15] != HEADERS_ACCESO:
        ws_acceso.update(range_name="A1:O1", values=[HEADERS_ACCESO])

@st.cache_data(ttl=120, show_spinner=False)
def cargar_personal():
    ss = get_spreadsheet()
    ws = ss.worksheet("Personal")
    rows = ws.get_all_values()
    if len(rows) < 2:
        return pd.DataFrame()
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["DNI_LIMPIO"] = df.iloc[:, 0].apply(limpiar_dni)
    return df

@st.cache_data(ttl=120, show_spinner=False)
def cargar_servicios():
    ss = get_spreadsheet()
    ws = ss.worksheet("Servicios")
    rows = ws.get_all_values()
    if len(rows) < 2:
        return []
    data = []
    for r in rows[1:]:
        while len(r) < 7:
            r.append("")
        data.append({
            "Fecha": r[0].strip(),
            "Dia": r[1].strip(),
            "Reparticion": r[2].strip(),
            "Dependencia": r[3].strip(),
            "Horario": r[4].strip(),
            "Efectivo_Designado": r[6].strip()
        })
    return data

@st.cache_data(ttl=60, show_spinner=False)
def cargar_encargados():
    ss = get_spreadsheet()
    ws = ss.worksheet("Encargados")
    rows = ws.get_all_values()
    if len(rows) < 2:
        return pd.DataFrame()
    enc = [r[:6] + [""] * (6 - len(r)) for r in rows[1:]]
    df = pd.DataFrame(enc, columns=["DNI", "Nombre", "Dependencia", "Rol", "Clave", "Clave Personal"])
    df["DNI_LIMPIO"] = df["DNI"].apply(limpiar_dni)
    return df

@st.cache_data(ttl=60, show_spinner=False)
def leer_config():
    ss = get_spreadsheet()
    ws = ss.worksheet("Config")
    vals = ws.get_all_values()
    estado = "ACTIVO"
    cupo = 1
    if len(vals) >= 2 and len(vals[1]) >= 1:
        estado = vals[1][0].strip().upper() or "ACTIVO"
    if len(vals) >= 2 and len(vals[1]) >= 2:
        try:
            cupo = int(vals[1][1])
        except ValueError:
            cupo = 1
    return estado, cupo

def actualizar_config(nuevo_estado=None, nuevo_cupo=None):
    ss = get_spreadsheet()
    ws = ss.worksheet("Config")
    estado_actual, cupo_actual = leer_config()
    est = nuevo_estado if nuevo_estado is not None else estado_actual
    cup = nuevo_cupo if nuevo_cupo is not None else cupo_actual
    ws.update(range_name="A1:B2", values=[["Estado", "Cupo_Default"], [est, str(cup)]])
    leer_config.clear()

@st.cache_data(ttl=60, show_spinner=False)
def cargar_reglas_cupo():
    ss = get_spreadsheet()
    ws = ss.worksheet("Config")
    vals = ws.get_all_values()
    reglas = []
    for idx, r in enumerate(vals[1:], start=2):
        if len(r) >= 7 and str(r[3]).strip():
            try:
                cupo_r = int(str(r[6]).strip())
            except ValueError:
                cupo_r = 2
            reglas.append({
                "fila": idx,
                "Reparticion": str(r[3]).strip(),
                "Hora_Inicio": str(r[4]).strip(),
                "Hora_Fin": str(r[5]).strip(),
                "Cupo": cupo_r
            })
    return reglas

def agregar_regla_cupo(reparticion, h_ini, h_fin, cupo):
    ss = get_spreadsheet()
    ws = ss.worksheet("Config")
    vals = ws.get_all_values()
    if not vals:
        ws.update(range_name="A1:G1", values=[["Estado", "Cupo_Default", "", "Reparticion", "Hora_Inicio", "Hora_Fin", "Cupo"]])
        vals = [["Estado", "Cupo_Default", "", "Reparticion", "Hora_Inicio", "Hora_Fin", "Cupo"]]
    elif len(vals[0]) < 7:
        ws.update(range_name="D1:G1", values=[["Reparticion", "Hora_Inicio", "Hora_Fin", "Cupo"]])
    fila_dest = 2
    for i in range(1, len(vals)):
        if len(vals[i]) >= 4 and str(vals[i][3]).strip():
            fila_dest = i + 2
    ws.update(range_name=f"D{fila_dest}:G{fila_dest}", values=[[reparticion, h_ini, h_fin, str(cupo)]])
    cargar_reglas_cupo.clear()

def eliminar_regla_cupo(fila_sheet):
    ss = get_spreadsheet()
    ws = ss.worksheet("Config")
    ws.update(range_name=f"D{fila_sheet}:G{fila_sheet}", values=[["", "", "", ""]])
    cargar_reglas_cupo.clear()

def obtener_cupo_aplicable(reparticion, dt_ref, cupo_default):
    reglas = cargar_reglas_cupo()
    t_ref = dt_ref.time()
    for r in reglas:
        if normalizar_texto(r["Reparticion"]) == normalizar_texto(reparticion):
            if hora_en_franja(t_ref, r["Hora_Inicio"], r["Hora_Fin"]):
                return r["Cupo"]
    return cupo_default

@st.cache_data(ttl=15, show_spinner=False)
def cargar_acceso_df():
    ws = get_ws_acceso()
    asegurar_headers_acceso(ws)
    vals = ws.get_all_values()
    if len(vals) < 2:
        return pd.DataFrame(columns=HEADERS_ACCESO)
    rows = [r[:15] + [""] * (15 - len(r)) for r in vals[1:]]
    df = pd.DataFrame(rows, columns=HEADERS_ACCESO)
    df["_FILA_SHEET"] = range(2, len(rows) + 2)
    return df

# ==========================================
# CRUZAMIENTO SILENCIOSO
# ==========================================
def buscar_turno_referencia(servicios, reparticion, dt_ref):
    fecha_hoy = dt_ref.strftime("%d/%m/%Y")
    fecha_ayer = (dt_ref - timedelta(days=1)).strftime("%d/%m/%Y")
    mejor = None
    for s in servicios:
        if not mapear_reparticion_servicio(s["Reparticion"], reparticion):
            continue
        if s["Fecha"] not in (fecha_hoy, fecha_ayer):
            continue
        ini, fin = parsear_rango_horario(s["Fecha"], s["Horario"])
        if not ini or not fin:
            continue
        if (ini - timedelta(minutes=60)) <= dt_ref <= (fin + timedelta(minutes=30)):
            mejor = {
                "Efectivo_Designado": s["Efectivo_Designado"],
                "Horario": s["Horario"],
                "Fecha": s["Fecha"],
                "dt_ini": ini,
                "dt_fin": fin
            }
            break
    return mejor

# ==========================================
# ESTADO DE SESIÓN + LECTURA DE ?rep= (SOLO QR EN FRÍO)
# ==========================================
if "efectivo" not in st.session_state:
    st.session_state.efectivo = None
if "reparticion_sel" not in st.session_state:
    st.session_state.reparticion_sel = None
if "rep_qr_preseleccionada" not in st.session_state:
    st.session_state.rep_qr_preseleccionada = None
if "es_admin" not in st.session_state:
    st.session_state.es_admin = False
if "vista_admin_login" not in st.session_state:
    st.session_state.vista_admin_login = False

if st.session_state.efectivo is None:
    _rep_qp = st.query_params.get("rep", "")
    if _rep_qp:
        _rep_norm = normalizar_texto(_rep_qp)
        _match_rep = next((r for r in REPARTICIONES if normalizar_texto(r) == _rep_norm), None)
        if _match_rep:
            st.session_state.rep_qr_preseleccionada = _match_rep

# ==========================================
# LECTURA DE ESTADO MANTENIMIENTO
# ==========================================
try:
    estado_app, cupo_default = leer_config()
except Exception as e:
    msg_error(f"Error conectando con Google Sheets. Verificá los Secrets y permisos. Detalle: {e}")
    st.stop()

# ==========================================
# MODO ADMINISTRADOR
# ==========================================
if st.session_state.es_admin:
    seccion("Panel Administrador UR5", "⚙️")
    df_acc = cargar_acceso_df()
    servicios = cargar_servicios()

    total_reg = len(df_acc)
    abiertos = len(df_acc[df_acc["HORA_EGRESO"] == ""]) if not df_acc.empty else 0
    alertas_df = (
        df_acc[df_acc["ESTADO_CRUCE"].str.contains("ALERTA|SUPERPOSICION", case=False, na=False)]
        if not df_acc.empty else pd.DataFrame()
    )
    cant_alertas = len(alertas_df)

    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(f'<div class="kpi-card"><div class="kpi-title">Registros</div><div class="kpi-value">{total_reg}</div></div>', unsafe_allow_html=True)
    with k2:
        st.markdown(f'<div class="kpi-card"><div class="kpi-title">En Curso</div><div class="kpi-value">{abiertos}</div></div>', unsafe_allow_html=True)
    with k3:
        clase_alerta = "kpi-card kpi-alert" if cant_alertas > 0 else "kpi-card"
        st.markdown(f'<div class="{clase_alerta}"><div class="kpi-title">Alertas</div><div class="kpi-value">{cant_alertas}</div></div>', unsafe_allow_html=True)

    col_a, col_b = st.columns(2)
    with col_a:
        st.markdown(f'<div class="info-box">Estado del sistema: <b>{estado_app}</b></div>', unsafe_allow_html=True)
    with col_b:
        if st.button("🚪 Cerrar sesión Admin"):
            st.session_state.es_admin = False
            st.rerun()

    separador()
    seccion("Configuración rápida", "🔧")
    c1, c2 = st.columns(2)
    with c1:
        if estado_app == "ACTIVO":
            if st.button("🚧 Activar Modo Mantenimiento"):
                actualizar_config(nuevo_estado="MANTENIMIENTO")
                st.rerun()
        else:
            if st.button("🟢 Desactivar Modo Mantenimiento"):
                actualizar_config(nuevo_estado="ACTIVO")
                st.rerun()
    with c2:
        nuevo_cupo = st.selectbox("Cupo general por defecto", [1, 2], index=0 if cupo_default == 1 else 1)
        if nuevo_cupo != cupo_default:
            actualizar_config(nuevo_cupo=nuevo_cupo)
            msg_ok(f"Cupo general actualizado a {nuevo_cupo}")

    st.markdown("#### 👥 Agregar efectivos por dependencia y horario")
    r_col1, r_col2 = st.columns(2)
    with r_col1:
        dep_regla = st.selectbox("Dependencia / Repartición", REPARTICIONES)
        cupo_regla = st.selectbox("Efectivos permitidos", [2, 3, 4], index=0)
    with r_col2:
        h_ini_regla = st.time_input("Hora inicio", value=dt_time(7, 30), step=1800)
        h_fin_regla = st.time_input("Hora fin", value=dt_time(13, 30), step=1800)

    if st.button("➕ Guardar regla de cupo"):
        agregar_regla_cupo(
            dep_regla,
            h_ini_regla.strftime("%H:%M"),
            h_fin_regla.strftime("%H:%M"),
            cupo_regla
        )
        msg_ok(f"Regla guardada: {dep_regla} ({h_ini_regla.strftime('%H:%M')} a {h_fin_regla.strftime('%H:%M')}) → {cupo_regla} efectivos.")
        st.rerun()

    reglas_activas = cargar_reglas_cupo()
    if reglas_activas:
        st.write("**Reglas activas:**")
        for rg in reglas_activas:
            rc1, rc2 = st.columns([4, 1])
            with rc1:
                st.write(f"• **{rg['Reparticion']}** — {rg['Hora_Inicio']} a {rg['Hora_Fin']} → **{rg['Cupo']} efectivos**")
            with rc2:
                if st.button("🗑️", key=f"del_{rg['fila']}"):
                    eliminar_regla_cupo(rg["fila"])
                    st.rerun()

    # Generador de QR
    separador()
    seccion("Generador de QR de Acceso", "📲")
    st.caption("Pegá la URL pública de tu aplicación en Streamlit Cloud para generar los códigos QR listos para imprimir.")
    url_base = st.text_input(
        "URL base de la PWA",
        value="https://adicionales-qr-ur5.streamlit.app",
        placeholder="https://tu-app.streamlit.app"
    ).strip().rstrip("/")

    qr_col1, qr_col2 = st.columns(2)
    with qr_col1:
        tipo_qr = st.selectbox("Tipo de QR", ["QR General (elegir puesto)", "QR por Repartición (directo al puesto)"])
    with qr_col2:
        if tipo_qr == "QR por Repartición (directo al puesto)":
            rep_qr = st.selectbox("Seleccionar Repartición", REPARTICIONES)
            url_final = f"{url_base}/?{urlencode({'rep': rep_qr})}"
            nombre_archivo = f"QR_{rep_qr.replace(' ', '_')}.png"
            etiqueta_qr = f"QR Puesto: {rep_qr}"
        else:
            rep_qr = None
            url_final = f"{url_base}/"
            nombre_archivo = "QR_General_Adicionales_UR5.png"
            etiqueta_qr = "QR General — Servicios Adicionales UR5"

    if url_base:
        qr_bytes = generar_qr_bytes(url_final)
        q1, q2 = st.columns([1, 2])
        with q1:
            st.image(qr_bytes, caption=etiqueta_qr, width=220)
        with q2:
            st.markdown(f'<div class="info-box"><b>Destino del QR:</b><br><code>{url_final}</code></div>', unsafe_allow_html=True)
            st.download_button(
                label="⬇️ Descargar QR en PNG",
                data=qr_bytes,
                file_name=nombre_archivo,
                mime="image/png",
                use_container_width=True
            )

    separador()
    if st.button("⏱️ Cerrar turnos pendientes con hora límite"):
        ws_acc = get_ws_acceso()
        updates = []
        ts_cierre = f"CIERRE AUTO {now_arg().strftime('%d/%m/%Y %H:%M:%S')}"
        for _, row in df_acc.iterrows():
            if not str(row["HORA_EGRESO"]).strip():
                try:
                    dt_ing = TZ_ARG.localize(datetime.strptime(
                        f"{row['FECHA_INGRESO']} {row['HORA_INGRESO']}",
                        "%d/%m/%Y %H:%M"
                    ))
                except Exception:
                    continue
                ref = buscar_turno_referencia(servicios, row["REPARTICION"], dt_ing)
                if ref and ref["dt_fin"]:
                    dt_fin = ref["dt_fin"]
                    if dt_fin < now_arg():
                        serv_calc = calcular_servicios(dt_ing, dt_fin)
                        fila = int(row["_FILA_SHEET"])
                        updates.append({
                            "range": f"E{fila}",
                            "values": [[str(serv_calc)]]
                        })
                        updates.append({
                            "range": f"I{fila}:J{fila}",
                            "values": [[dt_fin.strftime("%d/%m/%Y"), dt_fin.strftime("%H:%M")]]
                        })
                        updates.append({
                            "range": f"O{fila}",
                            "values": [[ts_cierre]]
                        })
        if updates:
            ws_acc.batch_update(updates)
        cargar_acceso_df.clear()
        msg_ok(f"Turnos cerrados automáticamente: {len(updates) // 3}")
        st.rerun()

    seccion("Registros de Asistencia", "📋")
    if df_acc.empty:
        st.write("Aún no hay registros en Acceso.")
    else:
        if not alertas_df.empty:
            msg_warn(f"Hay {len(alertas_df)} alerta(s) de superposición para verificar.")
            st.dataframe(alertas_df.drop(columns=["_FILA_SHEET"]), use_container_width=True)

        filtro_rep = st.selectbox("Filtrar por Repartición", ["TODAS"] + REPARTICIONES)
        df_vista = df_acc.drop(columns=["_FILA_SHEET"])
        if filtro_rep != "TODAS":
            df_vista = df_vista[df_vista["REPARTICION"] == filtro_rep]
        st.dataframe(df_vista, use_container_width=True)

    footer()
    st.stop()

# ==========================================
# LOGIN DE ADMINISTRADOR
# ==========================================
if st.session_state.vista_admin_login:
    seccion("Acceso Administrador", "🔐")
    dni_adm = st.text_input("DNI Administrador", autocomplete="off")
    clave_adm = st.text_input("Clave Personal", type="password")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Ingresar como Admin"):
            df_enc = cargar_encargados()
            dni_l = limpiar_dni(dni_adm)
            match = df_enc[(df_enc["DNI_LIMPIO"] == dni_l) & (df_enc["Rol"].str.upper() == "ADMINISTRADOR")]
            if not match.empty and str(match.iloc[0]["Clave Personal"]).strip() == clave_adm.strip():
                st.session_state.es_admin = True
                st.session_state.vista_admin_login = False
                st.rerun()
            else:
                msg_error("Credenciales incorrectas.")
    with col2:
        if st.button("↩️ Volver"):
            st.session_state.vista_admin_login = False
            st.rerun()
    footer()
    st.stop()

# ==========================================
# PANTALLA DE MANTENIMIENTO
# ==========================================
if estado_app != "ACTIVO":
    seccion("Sistema en Mantenimiento", "🚧")
    msg_warn("La aplicación se encuentra temporalmente en mantenimiento. Intente nuevamente en unos minutos.")
    st.markdown('<div class="admin-btn-wrap">', unsafe_allow_html=True)
    if st.button("🔐 Acceso Administrador"):
        st.session_state.vista_admin_login = True
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    footer()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 1: LOGIN DNI
# ==========================================
if st.session_state.efectivo is None:
    if st.session_state.rep_qr_preseleccionada:
        msg_info(f"Escaneaste el QR del puesto: <b>{st.session_state.rep_qr_preseleccionada}</b>. Ingresá tu DNI para continuar.")

    st.markdown("""
        <div class="welcome-card">
            <div class="welcome-title">📋 Control de Asistencia — Servicios Adicionales</div>
            Desde aquí el personal registra su <b>hora de ingreso y egreso</b> en puestos de adicional
            (ANSES, Banco Rioja, Banco Nación, Paneles y Tambo).
            <ol class="steps-list">
                <li>Ingresá tu <b>DNI</b> (sin puntos ni espacios).</li>
                <li>Elegí el <b>puesto o repartición</b>.</li>
                <li>Confirmá tu <b>fecha y hora de ingreso o egreso</b>.</li>
            </ol>
        </div>
    """, unsafe_allow_html=True)

    seccion("Identificación del Efectivo", "🪪")
    dni_input = st.text_input("DNI", placeholder="", autocomplete="off")
    if st.button("➡️ Ingresar"):
        dni_l = limpiar_dni(dni_input)
        if not dni_l:
            msg_error("Ingresá un número de DNI válido.")
        else:
            df_pers = cargar_personal()
            match = df_pers[df_pers["DNI_LIMPIO"] == dni_l]
            if not match.empty:
                row = match.iloc[0]
                st.session_state.efectivo = {
                    "nombre": str(row.iloc[1]).strip(),
                    "dni": dni_l,
                    "jerarquia": str(row.iloc[2]).strip(),
                    "dependencia": str(row.iloc[3]).strip()
                }
                if st.session_state.rep_qr_preseleccionada:
                    st.session_state.reparticion_sel = st.session_state.rep_qr_preseleccionada
                else:
                    st.session_state.reparticion_sel = None
                if "rep" in st.query_params:
                    st.query_params.clear()
                st.rerun()
            else:
                msg_error("El DNI ingresado no figura en la nómina de Personal.")

    separador()
    st.markdown('<div class="admin-btn-wrap">', unsafe_allow_html=True)
    if st.button("🔐 Acceso Administrador"):
        st.session_state.vista_admin_login = True
        st.rerun()
    st.markdown('</div>', unsafe_allow_html=True)
    footer()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 2: MOSAICO CON st.button
# ==========================================
ef = st.session_state.efectivo
st.markdown(
    f'''
    <div class="user-bar">
        <div class="avatar">{iniciales(ef["nombre"])}</div>
        <div>
            <div class="user-name">👮‍♂️ {ef["jerarquia"]} {ef["nombre"]}</div>
            <div class="user-dep">{ef["dependencia"]}</div>
        </div>
    </div>
    ''',
    unsafe_allow_html=True
)

if st.session_state.reparticion_sel is None:
    seccion("Seleccioná la repartición", "📍")
    for i in range(0, len(REPARTICIONES), 3):
        cols = st.columns(3)
        for j in range(3):
            idx = i + j
            if idx < len(REPARTICIONES):
                rep_item = REPARTICIONES[idx]
                with cols[j]:
                    if st.button(f"🏢 {rep_item}", use_container_width=True, key=f"rep_{idx}"):
                        st.session_state.reparticion_sel = rep_item
                        st.rerun()

    separador()
    if st.button("🚪 Salir / Cambiar DNI"):
        st.session_state.efectivo = None
        st.session_state.rep_qr_preseleccionada = None
        if "rep" in st.query_params:
            st.query_params.clear()
        st.rerun()
    footer()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 3: INGRESO / EGRESO
# ==========================================
rep_actual = st.session_state.reparticion_sel
seccion(f"Puesto: {rep_actual}", "📍")

ahora_sys = now_arg()
df_acc = cargar_acceso_df()

abiertos_propios = df_acc[
    (df_acc["DNI"] == ef["dni"]) &
    (df_acc["REPARTICION"] == rep_actual) &
    (df_acc["HORA_EGRESO"] == "")
]

tiene_abierto = not abiertos_propios.empty

if "ultimo_aviso" in st.session_state:
    msg_ok(st.session_state.pop("ultimo_aviso"))

if tiene_abierto:
    reg_propio = abiertos_propios.iloc[-1]
    try:
        dt_ing_abierto = TZ_ARG.localize(datetime.strptime(
            f"{reg_propio['FECHA_INGRESO']} {reg_propio['HORA_INGRESO']}",
            "%d/%m/%Y %H:%M"
        ))
        val_fecha_ing = dt_ing_abierto.date()
        val_hora_ing = dt_ing_abierto.time()
    except Exception:
        val_fecha_ing = ahora_sys.date()
        val_hora_ing = ahora_sys.time()

    msg_info(
        f"Tenés un <b>ingreso abierto</b> desde el <b>{reg_propio['FECHA_INGRESO']}</b> "
        f"a las <b>{reg_propio['HORA_INGRESO']}</b>. "
        "Al finalizar tu turno, registrá tu <b>EGRESO</b>."
    )
else:
    val_fecha_ing = ahora_sys.date()
    val_hora_ing = ahora_sys.time()

col_ing, col_egr = st.columns(2)

# ---------- COLUMNA INGRESO ----------
with col_ing:
    st.markdown('<div class="fecha-hora-wrap">', unsafe_allow_html=True)
    fecha_ing = st.date_input(
        "📅 Fecha ingreso",
        value=val_fecha_ing,
        format="DD/MM/YYYY",
        disabled=tiene_abierto,
        key=f"fecha_ing_{tiene_abierto}",
    )
    hora_ing = st.time_input(
        "🕒 Hora ingreso",
        value=val_hora_ing,
        step=60,
        disabled=tiene_abierto,
        key=f"hora_ing_{tiene_abierto}",
    )
    st.markdown('</div>', unsafe_allow_html=True)

    texto_btn_ing = "✅ INGRESO REGISTRADO" if tiene_abierto else "🟢 MARCAR INGRESO"
    if st.button(texto_btn_ing, use_container_width=True, disabled=tiene_abierto, key="btn_ingreso"):
        # Re-chequear directo en Sheets antes de grabar para evitar doble clic
        cargar_acceso_df.clear()
        df_check = cargar_acceso_df()
        ya_abierto = not df_check[
            (df_check["DNI"] == ef["dni"]) &
            (df_check["REPARTICION"] == rep_actual) &
            (df_check["HORA_EGRESO"] == "")
        ].empty

        if ya_abierto:
            msg_warn("Tu ingreso ya estaba registrado.")
            st.rerun()

        ws_acc = get_ws_acceso()
        dt_ing_sel = TZ_ARG.localize(datetime.combine(fecha_ing, hora_ing))
        servicios = cargar_servicios()
        ref = buscar_turno_referencia(servicios, rep_actual, dt_ing_sel)
        designado = ref["Efectivo_Designado"] if ref else ""

        if not designado:
            estado_cruce = "SIN DESIGNACIÓN"
        elif normalizar_texto(ef["nombre"]) == normalizar_texto(designado):
            estado_cruce = "OK"
        else:
            estado_cruce = "REEMPLAZO"

        conflicto = detectar_superposicion_mismo_efectivo(df_check, ef["dni"], dt_ing_sel)
        if conflicto:
            estado_cruce += f" | ALERTA: SUPERPOSICIÓN MISMO EFECTIVO ({conflicto})"

        cupo_aplicable = obtener_cupo_aplicable(rep_actual, dt_ing_sel, cupo_default)

        abiertos_otros = df_check[
            (df_check["DNI"] != ef["dni"]) &
            (df_check["REPARTICION"] == rep_actual) &
            (df_check["HORA_EGRESO"] == "")
        ]

        if len(abiertos_otros) >= cupo_aplicable:
            reg_otro = abiertos_otros.iloc[-1]
            try:
                dt_ing_otro = TZ_ARG.localize(datetime.strptime(
                    f"{reg_otro['FECHA_INGRESO']} {reg_otro['HORA_INGRESO']}", "%d/%m/%Y %H:%M"
                ))
                minutos_desde_otro = (dt_ing_sel - dt_ing_otro).total_seconds() / 60.0
            except Exception:
                dt_ing_otro = dt_ing_sel
                minutos_desde_otro = 999

            if minutos_desde_otro >= 180:
                serv_otro = calcular_servicios(dt_ing_otro, dt_ing_sel)
                fila_otro = int(reg_otro["_FILA_SHEET"])
                ws_acc.update_cell(fila_otro, 5, str(serv_otro))
                ws_acc.update_cell(fila_otro, 9, dt_ing_sel.strftime("%d/%m/%Y"))
                ws_acc.update_cell(fila_otro, 10, dt_ing_sel.strftime("%H:%M"))
                ws_acc.update_cell(fila_otro, 15, f"CIERRE RELEVO {now_arg().strftime('%d/%m/%Y %H:%M:%S')}")
            else:
                estado_cruce += " | ALERTA: SUPERPOSICIÓN"

        id_reg = uuid.uuid4().hex[:8].upper()
        timestamp_real = now_arg().strftime("%d/%m/%Y %H:%M:%S")
        nueva_fila = [
            ef["nombre"],
            ef["dni"],
            ef["jerarquia"],
            ef["dependencia"],
            "1",
            rep_actual,
            dt_ing_sel.strftime("%d/%m/%Y"),
            dt_ing_sel.strftime("%H:%M"),
            "",
            "",
            designado,
            estado_cruce,
            id_reg,
            timestamp_real,
            ""
        ]
        ws_acc.append_row(nueva_fila, value_input_option="USER_ENTERED")
        cargar_acceso_df.clear()
        st.session_state["ultimo_aviso"] = f"Ingreso registrado correctamente ({dt_ing_sel.strftime('%d/%m/%Y %H:%M')})."
        st.rerun()

# ---------- COLUMNA EGRESO ----------
with col_egr:
    st.markdown('<div class="fecha-hora-wrap">', unsafe_allow_html=True)
    fecha_egr = st.date_input(
        "📅 Fecha egreso",
        value=ahora_sys.date(),
        format="DD/MM/YYYY",
        disabled=not tiene_abierto,
        key=f"fecha_egr_{tiene_abierto}",
    )
    hora_egr = st.time_input(
        "🕒 Hora egreso",
        value=ahora_sys.time(),
        step=60,
        disabled=not tiene_abierto,
        key=f"hora_egr_{tiene_abierto}",
    )
    st.markdown('</div>', unsafe_allow_html=True)

    if st.button("🔴 MARCAR EGRESO", use_container_width=True, disabled=not tiene_abierto, key="btn_egreso"):
        ws_acc = get_ws_acceso()
        reg_propio = abiertos_propios.iloc[-1]
        dt_egr_sel = TZ_ARG.localize(datetime.combine(fecha_egr, hora_egr))
        try:
            dt_ing_reg = TZ_ARG.localize(datetime.strptime(
                f"{reg_propio['FECHA_INGRESO']} {reg_propio['HORA_INGRESO']}",
                "%d/%m/%Y %H:%M"
            ))
        except Exception:
            dt_ing_reg = dt_egr_sel

        if dt_egr_sel.date() == dt_ing_reg.date() and dt_egr_sel.time() < dt_ing_reg.time():
            dt_egr_sel += timedelta(days=1)
        elif dt_egr_sel < dt_ing_reg:
            msg_error(
                "La fecha/hora de egreso es anterior a la de ingreso. "
                "Verificá los datos: no se registró el egreso."
            )
            st.stop()

        timestamp_egr = now_arg().strftime("%d/%m/%Y %H:%M:%S")
        serv_total = calcular_servicios(dt_ing_reg, dt_egr_sel)
        fila = int(reg_propio["_FILA_SHEET"])
        ws_acc.update_cell(fila, 5, str(serv_total))
        ws_acc.update_cell(fila, 9, dt_egr_sel.strftime("%d/%m/%Y"))
        ws_acc.update_cell(fila, 10, dt_egr_sel.strftime("%H:%M"))
        ws_acc.update_cell(fila, 15, timestamp_egr)
        cargar_acceso_df.clear()
        st.session_state["ultimo_aviso"] = f"Egreso registrado correctamente ({dt_egr_sel.strftime('%d/%m/%Y %H:%M')})."
        st.rerun()

separador()
if st.button("↩️ Volver a Reparticiones"):
    st.session_state.reparticion_sel = None
    st.session_state.rep_qr_preseleccionada = None
    if "rep" in st.query_params:
        st.query_params.clear()
    st.rerun()

footer()
