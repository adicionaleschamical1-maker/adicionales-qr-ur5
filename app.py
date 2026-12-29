import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import pandas as pd
from datetime import datetime, timedelta
import pytz
import re
import unicodedata
import uuid

# ==========================================
# CONFIGURACIÓN GENERAL
# ==========================================
st.set_page_config(
    page_title="UR V - Asistencia Adicionales",
    page_icon="👮‍♂️",
    layout="centered",
    initial_sidebar_state="collapsed"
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
    "FECHA",
    "HORA_INGRESO",
    "HORA_EGRESO",
    "EFECTIVO_DESIGNADO",
    "ESTADO_CRUCE",
    "ID_REGISTRO"
]

# ==========================================
# ESTILOS VISUALES (DISEÑO INSTITUCIONAL UR V)
# ==========================================
st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        font-size: 14px;
    }
    .stApp {
        background-color: #f4f7f9;
    }

    .header-container {
        background: linear-gradient(135deg, #001f3f 0%, #003366 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 1.2rem;
        box-shadow: 0 4px 10px rgba(0,31,63,0.18);
        border-bottom: 3px solid #D4AF37;
    }
    .header-inst {
        font-size: 1.05rem;
        font-weight: 700;
        letter-spacing: 0.8px;
        text-transform: uppercase;
    }
    .header-sub {
        font-size: 0.82rem;
        font-weight: 500;
        color: #e2e8f0;
        margin-top: 2px;
    }
    .badge-inst {
        background: rgba(212, 175, 55, 0.18);
        border: 1px solid #D4AF37;
        display: inline-block;
        padding: 2px 10px;
        border-radius: 12px;
        font-size: 0.72rem;
        font-weight: 600;
        color: #FFD700;
        letter-spacing: 0.8px;
        margin-top: 4px;
    }

    h1, h2, h3, h4 {
        color: #002060 !important;
        font-weight: 700 !important;
    }

    .kpi-card {
        background: white;
        border-radius: 10px;
        padding: 12px 10px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.06);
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
        font-size: 1.2rem;
        font-weight: 700;
        color: #002060;
        margin-top: 4px;
    }
    .kpi-alert { border-left-color: #d9534f; }
    .kpi-alert .kpi-value { color: #d9534f; }

    input, textarea, select {
        border-radius: 8px !important;
        border: 1px solid #cbd5e1 !important;
    }

    .stButton > button, div.stFormSubmitButton > button {
        width: 100%;
        border-radius: 8px !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        background-color: #002060 !important;
        color: white !important;
        border: none !important;
        padding: 0.7rem 0.8rem !important;
        box-shadow: 0 2px 4px rgba(0,32,96,0.18) !important;
        margin-bottom: 0.3rem;
    }
    .stButton > button:hover, div.stFormSubmitButton > button:hover {
        background-color: #003366 !important;
    }

    .ok-box {
        background: #ffffff;
        border-left: 4px solid #28a745;
        padding: 12px 14px;
        border-radius: 8px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.05);
        color: #1e7e34;
        font-weight: 700;
        text-align: center;
        margin: 12px 0;
    }

    .info-box {
        background: #fffbeb;
        border: 1px solid #fde68a;
        border-left: 4px solid #d97706;
        padding: 12px 14px;
        border-radius: 8px;
        margin: 12px 0;
        font-size: 0.88rem;
        line-height: 1.45;
        color: #1e293b;
    }

    .turno-banner {
        padding: 8px 12px;
        border-radius: 6px;
        color: #ffffff;
        font-weight: 700;
        font-size: 0.88rem;
        letter-spacing: 0.4px;
        margin-bottom: 10px;
        background: #003366;
        text-align: center;
    }

    div[data-testid="stNotification"] {
        padding: 10px 12px;
        border-radius: 8px;
        font-size: 0.85rem;
    }
    </style>

    <div class="header-container">
        <div class="header-inst">👮‍♂️ POLICÍA DE LA PROVINCIA DE LA RIOJA</div>
        <div class="header-sub">UNIDAD REGIONAL QUINTA — ASISTENCIA ADICIONALES</div>
        <div class="badge-inst">REGISTRO OPERATIVO</div>
    </div>
""", unsafe_allow_html=True)

# ==========================================
# UTILIDADES DE LIMPIEZA Y TIEMPO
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

def calcular_servicios(dt_inicio, dt_fin):
    """4 hs reloj (240 min) + 30 min tolerancia (270 min) por servicio."""
    diff_min = (dt_fin - dt_inicio).total_seconds() / 60.0
    if diff_min <= 0:
        return 1
    if diff_min <= 270:
        return 1
    extra = diff_min - 270
    return 1 + int((extra - 1) // 240) + 1

def parsear_rango_horario(fecha_str, horario_str):
    """Convierte '07:30 a 11:30' o '22:00 a 06:00' a (dt_inicio, dt_fin)."""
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

def get_spreadsheet():
    return get_gs_client().open_by_key(SHEET_ID)

def asegurar_headers_acceso(ws_acceso):
    valores = ws_acceso.get_all_values()
    if not valores or valores[0][:12] != HEADERS_ACCESO:
        ws_acceso.update(range_name="A1:L1", values=[HEADERS_ACCESO])

@st.cache_data(ttl=60)
def cargar_personal():
    ss = get_spreadsheet()
    ws = ss.worksheet("Personal")
    rows = ws.get_all_values()
    if len(rows) < 2:
        return pd.DataFrame()
    df = pd.DataFrame(rows[1:], columns=rows[0])
    df["DNI_LIMPIO"] = df.iloc[:, 0].apply(limpiar_dni)
    return df

@st.cache_data(ttl=60)
def cargar_servicios():
    ss = get_spreadsheet()
    ws = ss.worksheet("Servicios")
    rows = ws.get_all_values()
    if len(rows) < 2:
        return []
    # Ignoramos Col F (índice 5). Usamos A-E (0..4) y G (6)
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

@st.cache_data(ttl=30)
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

def cargar_acceso_df():
    ss = get_spreadsheet()
    ws = ss.worksheet("Acceso")
    asegurar_headers_acceso(ws)
    vals = ws.get_all_values()
    if len(vals) < 2:
        return pd.DataFrame(columns=HEADERS_ACCESO), ws
    rows = [r[:12] + [""] * (12 - len(r)) for r in vals[1:]]
    df = pd.DataFrame(rows, columns=HEADERS_ACCESO)
    df["_FILA_SHEET"] = range(2, len(rows) + 2)
    return df, ws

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
# ESTADO DE SESIÓN
# ==========================================
if "efectivo" not in st.session_state:
    st.session_state.efectivo = None
if "reparticion_sel" not in st.session_state:
    st.session_state.reparticion_sel = None
if "es_admin" not in st.session_state:
    st.session_state.es_admin = False
if "vista_admin_login" not in st.session_state:
    st.session_state.vista_admin_login = False

# ==========================================
# LECTURA DE ESTADO MANTENIMIENTO
# ==========================================
try:
    estado_app, cupo_default = leer_config()
except Exception as e:
    st.error(f"Error conectando con Google Sheets. Verificá los Secrets y permisos. Detalle: {e}")
    st.stop()

# ==========================================
# MODO ADMINISTRADOR
# ==========================================
if st.session_state.es_admin:
    st.subheader("⚙️ Panel Administrador UR5")
    df_acc, ws_acc = cargar_acceso_df()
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

    st.divider()
    st.subheader("🔧 Configuración rápida")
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
        nuevo_cupo = st.selectbox("Cupo simultáneo por servicio", [1, 2], index=0 if cupo_default == 1 else 1)
        if nuevo_cupo != cupo_default:
            actualizar_config(nuevo_cupo=nuevo_cupo)
            st.success(f"Cupo actualizado a {nuevo_cupo}")

    st.divider()
    if st.button("⏱️ Cerrar turnos pendientes con hora límite"):
        cerrados = 0
        for _, row in df_acc.iterrows():
            if not str(row["HORA_EGRESO"]).strip():
                try:
                    dt_ing = TZ_ARG.localize(datetime.strptime(f"{row['FECHA']} {row['HORA_INGRESO']}", "%d/%m/%Y %H:%M"))
                except Exception:
                    continue
                ref = buscar_turno_referencia(servicios, row["REPARTICION"], dt_ing)
                if ref and ref["dt_fin"]:
                    dt_fin = ref["dt_fin"]
                    if dt_fin < now_arg():
                        serv_calc = calcular_servicios(dt_ing, dt_fin)
                        fila = int(row["_FILA_SHEET"])
                        ws_acc.update_cell(fila, 5, str(serv_calc))
                        ws_acc.update_cell(fila, 9, dt_fin.strftime("%H:%M"))
                        cerrados += 1
        st.success(f"Turnos cerrados automáticamente: {cerrados}")
        st.rerun()

    st.subheader("📋 Registros de Asistencia")
    if df_acc.empty:
        st.write("Aún no hay registros en Acceso.")
    else:
        if not alertas_df.empty:
            st.warning(f"⚠️ Hay {len(alertas_df)} alerta(s) de superposición para verificar.")
            st.dataframe(alertas_df.drop(columns=["_FILA_SHEET"]), use_container_width=True)

        filtro_rep = st.selectbox("Filtrar por Repartición", ["TODAS"] + REPARTICIONES)
        df_vista = df_acc.drop(columns=["_FILA_SHEET"])
        if filtro_rep != "TODAS":
            df_vista = df_vista[df_vista["REPARTICION"] == filtro_rep]
        st.dataframe(df_vista, use_container_width=True)

    st.stop()

# ==========================================
# LOGIN DE ADMINISTRADOR (DISCRETO)
# ==========================================
if st.session_state.vista_admin_login:
    st.subheader("🔐 Acceso Administrador")
    dni_adm = st.text_input("DNI Administrador")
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
                st.error("Credenciales incorrectas.")
    with col2:
        if st.button("↩️ Volver"):
            st.session_state.vista_admin_login = False
            st.rerun()
    st.stop()

# ==========================================
# PANTALLA DE MANTENIMIENTO
# ==========================================
if estado_app != "ACTIVO":
    st.subheader("🚧 Sistema en Mantenimiento")
    st.warning("La aplicación se encuentra temporalmente en mantenimiento. Intente nuevamente en unos minutos.")
    if st.button("🔐 Acceso Administrador"):
        st.session_state.vista_admin_login = True
        st.rerun()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 1: LOGIN DNI
# ==========================================
if st.session_state.efectivo is None:
    st.subheader("🪪 Identificación del Efectivo")
    st.write("Ingresá tu **DNI** (sin puntos ni espacios) para registrar tu asistencia.")
    dni_input = st.text_input("DNI", placeholder="Ej: 30588807")
    if st.button("➡️ Ingresar"):
        dni_l = limpiar_dni(dni_input)
        if not dni_l:
            st.error("Ingresá un número de DNI válido.")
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
                st.session_state.reparticion_sel = None
                st.rerun()
            else:
                st.error("El DNI ingresado no figura en la nómina de Personal.")

    st.divider()
    if st.button("🔐 Acceso Administrador"):
        st.session_state.vista_admin_login = True
        st.rerun()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 2: 6 BOTONES
# ==========================================
ef = st.session_state.efectivo
st.markdown(
    f'<div class="turno-banner">👮‍♂️ {ef["jerarquia"]} {ef["nombre"]} — {ef["dependencia"]}</div>',
    unsafe_allow_html=True
)

if st.session_state.reparticion_sel is None:
    st.subheader("📍 Seleccioná la repartición")
    for rep in REPARTICIONES:
        if st.button(f"🏢 {rep}"):
            st.session_state.reparticion_sel = rep
            st.rerun()
    st.divider()
    if st.button("🚪 Salir / Cambiar DNI"):
        st.session_state.efectivo = None
        st.rerun()
    st.stop()

# ==========================================
# VISTA EFECTIVO - PANTALLA 3: INGRESO / EGRESO
# ==========================================
rep_actual = st.session_state.reparticion_sel
st.subheader(f"📍 Puesto: {rep_actual}")

ahora_sys = now_arg()
st.markdown(
    f'<div class="info-box">📅 Fecha del sistema: <b>{ahora_sys.strftime("%d/%m/%Y")}</b></div>',
    unsafe_allow_html=True
)

# El efectivo define la hora (precargada con la hora actual)
hora_elegida = st.time_input("🕒 Hora de registro", value=ahora_sys.time(), step=60)
ahora = TZ_ARG.localize(datetime.combine(ahora_sys.date(), hora_elegida))

df_acc, ws_acc = cargar_acceso_df()

# Buscar si este mismo efectivo tiene un turno abierto en esta repartición
abiertos_propios = df_acc[
    (df_acc["DNI"] == ef["dni"]) &
    (df_acc["REPARTICION"] == rep_actual) &
    (df_acc["HORA_EGRESO"] == "")
]

if not abiertos_propios.empty:
    reg_propio = abiertos_propios.iloc[-1]
    st.info(f"Tenés un ingreso abierto desde las **{reg_propio['HORA_INGRESO']}** ({reg_propio['FECHA']}).")
    if st.button("🔴 MARCAR EGRESO", type="primary"):
        try:
            dt_ing = TZ_ARG.localize(datetime.strptime(f"{reg_propio['FECHA']} {reg_propio['HORA_INGRESO']}", "%d/%m/%Y %H:%M"))
        except Exception:
            dt_ing = ahora
        dt_egr = ahora
        if dt_egr < dt_ing:
            dt_egr += timedelta(days=1)
        serv_total = calcular_servicios(dt_ing, dt_egr)
        fila = int(reg_propio["_FILA_SHEET"])
        ws_acc.update_cell(fila, 5, str(serv_total))
        ws_acc.update_cell(fila, 9, dt_egr.strftime("%H:%M"))
        st.markdown('<div class="ok-box">✅ Egreso registrado correctamente</div>', unsafe_allow_html=True)
        st.session_state.reparticion_sel = None
else:
    if st.button("🟢 MARCAR INGRESO", type="primary"):
        servicios = cargar_servicios()
        ref = buscar_turno_referencia(servicios, rep_actual, ahora)
        designado = ref["Efectivo_Designado"] if ref else ""

        # Cruzamiento silencioso contra columna G
        if not designado:
            estado_cruce = "SIN DESIGNACIÓN"
        elif normalizar_texto(ef["nombre"]) == normalizar_texto(designado):
            estado_cruce = "OK"
        else:
            estado_cruce = "REEMPLAZO"

        # Verificar otros turnos abiertos en esta misma repartición
        abiertos_otros = df_acc[
            (df_acc["DNI"] != ef["dni"]) &
            (df_acc["REPARTICION"] == rep_actual) &
            (df_acc["HORA_EGRESO"] == "")
        ]

        if not abiertos_otros.empty and cupo_default == 1:
            reg_otro = abiertos_otros.iloc[-1]
            try:
                dt_ing_otro = TZ_ARG.localize(datetime.strptime(f"{reg_otro['FECHA']} {reg_otro['HORA_INGRESO']}", "%d/%m/%Y %H:%M"))
                minutos_desde_otro = (ahora - dt_ing_otro).total_seconds() / 60.0
            except Exception:
                dt_ing_otro = ahora
                minutos_desde_otro = 999

            if minutos_desde_otro >= 180:
                serv_otro = calcular_servicios(dt_ing_otro, ahora)
                fila_otro = int(reg_otro["_FILA_SHEET"])
                ws_acc.update_cell(fila_otro, 5, str(serv_otro))
                ws_acc.update_cell(fila_otro, 9, ahora.strftime("%H:%M"))
            else:
                estado_cruce += " | ALERTA: SUPERPOSICIÓN"

        id_reg = uuid.uuid4().hex[:8].upper()
        nueva_fila = [
            ef["nombre"],
            ef["dni"],
            ef["jerarquia"],
            ef["dependencia"],
            "1",
            rep_actual,
            ahora.strftime("%d/%m/%Y"),
            ahora.strftime("%H:%M"),
            "",
            designado,
            estado_cruce,
            id_reg
        ]
        ws_acc.append_row(nueva_fila, value_input_option="USER_ENTERED")
        st.markdown('<div class="ok-box">✅ Ingreso registrado correctamente</div>', unsafe_allow_html=True)
        st.session_state.reparticion_sel = None

if st.button("↩️ Volver a Reparticiones"):
    st.session_state.reparticion_sel = None
    st.rerun()
