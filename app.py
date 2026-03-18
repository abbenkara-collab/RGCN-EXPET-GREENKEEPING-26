import streamlit as st
import pandas as pd
import numpy as np
import os
import math
import requests
from datetime import datetime, timedelta
from fpdf import FPDF

# --- 1. CONFIGURATION ---
st.set_page_config(
    page_title="Cabo Negro Expert v6.0",
    layout="wide",
    page_icon="⛳",
    initial_sidebar_state="collapsed" 
)

# --- 2. STYLE CSS (Interface Golf Professionnelle) ---
st.markdown("""
    <style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    .stAlert { border-radius: 12px; }
    .metric-box {
        background-color: #ffffff;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        text-align: center;
    }
    </style>
    """, unsafe_allow_html=True)

# --- 3. PARAMÈTRES & FICHIERS ---
STOCK_FILE = "stocks_magasin.csv"
LOG_FILE = "historique_sorties_2026.csv"
PLANNING_FILE = "Programme de traitement Phyto 2026.xlsx"
MATERIEL_FILE = "Entretien du parc materiel.xlsx"

CITY_LAT, CITY_LON = 35.78, -5.32
GDD_THRESHOLD = 200.0 
BASE_TEMP = 10.0

# --- 4. FONCTIONS TECHNIQUES ---

def get_weather():
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={CITY_LAT}&longitude={CITY_LON}&current=temperature_2m,relative_humidity_2m&timezone=auto"
        res = requests.get(url).json()
        t, h = res['current']['temperature_2m'], res['current']['relative_humidity_2m']
        # Formule Smith-Kerns (Indice Dollar Spot)
        x = -9.99 + (0.177 * t) + (0.061 * h)
        risk = round((math.exp(x)/(1+math.exp(x)))*100, 1)
        return t, h, risk
    except: return 22.0, 75.0, 15.0

def generate_phyto_pdf(produit, action, propriete, date_str, endroit):
    try:
        pdf = FPDF()
        pdf.add_page()
        # En-tête Vert Cabo Negro
        pdf.set_fill_color(34, 139, 34) 
        pdf.rect(0, 0, 210, 45, 'F')
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("helvetica", 'B', 18)
        pdf.cell(0, 15, "ROYAL GOLF CABONEGRO", ln=True, align='C')
        pdf.set_font("helvetica", 'B', 12)
        pdf.cell(0, 8, "ORDRE D'APPLICATION TRAITEMENT PHYTOSANITAIRE", ln=True, align='C')
        
        pdf.ln(25); pdf.set_text_color(0, 0, 0); pdf.set_draw_color(34, 139, 34)
        
        # Données (Sans accents pour compatibilité totale PDF)
        items = [
            ("Date de l'application", str(date_str)),
            ("Zone concernee", str(endroit)),
            ("Produit a appliquer", str(produit)),
            ("Type d'action", str(action)),
            ("Dosage / Propriete", str(propriete)),
            ("Nom de l'applicateur", "................................................")
        ]
        for label, valeur in items:
            pdf.set_fill_color(240, 255, 240); pdf.set_font("helvetica", 'B', 10)
            pdf.cell(65, 12, f" {label}", border=1, fill=True)
            pdf.set_font("helvetica", '', 10); pdf.cell(130, 12, f" {valeur}", border=1, ln=True)

        pdf.ln(20); pdf.set_font("helvetica", 'B', 10)
        pdf.cell(95, 10, "Visa Direction / Greenkeeper", border='TLR', align='C')
        pdf.cell(95, 10, "Visa Responsable Traitement", border='TLR', align='C', ln=True)
        pdf.cell(95, 30, "", border='BLR'); pdf.cell(95, 30, "", border='BLR', ln=True)
        
        return bytes(pdf.output())
    except Exception as e: return f"Erreur PDF: {str(e)}".encode()

# --- 5. LOGIQUE PRINCIPALE ---
st.title("⛳ Cabo Negro Expert v6.0")
temp, hum, sk_risk = get_weather()
gdd_today = max(0, temp - BASE_TEMP)

tabs = st.tabs(["🦠 DOLLAR SPOT", "🌱 GDD & CROISSANCE", "💊 PLANIFICATION", "🚜 MATÉRIEL"])

# Chargement Historique
df_history = pd.DataFrame()
if os.path.exists(LOG_FILE):
    df_history = pd.read_csv(LOG_FILE)
    df_history['Date'] = pd.to_datetime(df_history['Date'], errors='coerce')
    df_history['Jour'] = df_history['Date'].dt.date

# --- TAB 1 : DOLLAR SPOT ---
with tabs[0]:
    risk_color = "green" if sk_risk < 20 else ("#FFD700" if sk_risk < 30 else "red")
    st.markdown(f"### Indice Risque Actuel : <span style='color:{risk_color};'>{sk_risk}%</span>", unsafe_allow_html=True)
    if not df_history.empty:
        df_sk = df_history[df_history['Produit'] == 'SK_TRACE'].groupby('Jour')['Quantite'].mean()
        st.line_chart(df_sk, color="#0000FF")

# --- TAB 2 : GDD & CROISSANCE ---
with tabs[1]:
    st.header("🌱 Suivi Agronomique Paspalum")
    cumul_val = 0.0
    if os.path.exists(STOCK_FILE):
        df_s = pd.read_csv(STOCK_FILE); res = df_s.loc[df_s["Produit"] == "GDD_CUMUL", "Stock_Reel"]
        if not res.empty: cumul_val = float(res.values[0])
    
    nouveau_cumul = round(cumul_val + gdd_today, 1)
    st.markdown(f"### Cumul Cycle : <span style='color:green;'>{nouveau_cumul}</span> / <span style='color:red;'>{GDD_THRESHOLD}</span>", unsafe_allow_html=True)
    
    col_a, col_b = st.columns(2)
    with col_a:
        vol = st.number_input("Volume Tonte (L/100m²)", min_value=0.0, step=0.1)
        if st.button("💾 Enregistrer la mesure"):
            pd.DataFrame([{"Produit": "GDD_CUMUL", "Stock_Reel": nouveau_cumul}]).to_csv(STOCK_FILE, index=False)
            now = datetime.now().strftime("%Y-%m-%d %H:%M")
            new_log = pd.DataFrame([{"Date": now, "Produit": "GDD_TRACE", "Quantite": nouveau_cumul, "Type": "SYNC"},
                                    {"Date": now, "Produit": "VOL_TONTE", "Quantite": vol, "Type": "MESURE"},
                                    {"Date": now, "Produit": "SK_TRACE", "Quantite": sk_risk, "Type": "SYNC"}])
            new_log.to_csv(LOG_FILE, mode='a', header=not os.path.exists(LOG_FILE), index=False)
            st.success("Donnees sauvegardees !")
            st.rerun()
    with col_b:
        if st.button("♻️ Reset Cycle Primo Maxx"):
            pd.DataFrame([{"Produit": "GDD_CUMUL", "Stock_Reel": 0.0}]).to_csv(STOCK_FILE, index=False)
            st.warning("Compteur GDD remis a zero.")
            st.rerun()

    if not df_history.empty:
        st.subheader("📈 Correlation Croissance vs Climat")
        df_p = df_history[df_history['Produit'].isin(['GDD_TRACE', 'VOL_TONTE'])].pivot_table(index='Jour', columns='Produit', values='Quantite', aggfunc='max')
        st.line_chart(df_p)

# --- TAB 3 : PLANIFICATION ---
with tabs[2]:
    st.header("💊 Planification des Traitements")
    if os.path.exists(PLANNING_FILE):
        xls = pd.ExcelFile(PLANNING_FILE)
        
        # LOGIQUE ANTI-TRADUCTION : On force GREENS pour l'affichage
        noms_zones = []
        for s in xls.sheet_names:
            s_up = s.upper().strip()
            if any(k in s_up for k in ["VERT", "VERTS", "LEGUME", "LÉGUME"]):
                noms_zones.append("GREENS")
            else:
                noms_zones.append(s)
        
        choix = st.selectbox("Selectionner la Zone :", range(len(noms_zones)), format_func=lambda x: noms_zones[x])
        nom_reel = xls.sheet_names[choix]
        nom_propre = noms_zones[choix]
        
        df_p = pd.read_excel(PLANNING_FILE, sheet_name=nom_reel, skiprows=3).dropna(how='all', axis=0)
        auj = pd.to_datetime(datetime.now().date())
        col_date = next((c for c in df_p.columns if any(k in c.lower() for k in ["date", "période", "periode"])), None)
        
        if col_date:
            df_p[col_date] = pd.to_datetime(df_p[col_date], errors='coerce')
            
            # --- 1. BOUTON PROCHAIN TRAITEMENT ---
            prochain_df = df_p[df_p[col_date] >= auj].sort_values(by=col_date)
            if not prochain_df.empty:
                nx_row = prochain_df.iloc[0]
                p_nx, d_nx = str(nx_row.get('Produit', 'Traitement')), nx_row[col_date].strftime('%d/%m/%Y')
                
                st.info(f"📅 **Prochain traitement sur {nom_propre} : {p_nx} le {d_nx}**")
                
                pdf_nx = generate_phyto_pdf(p_nx, str(nx_row.get('Action', '-')), 
                                            str(nx_row.get('Propriété', nx_row.get('Propriete', '-'))), 
                                            d_nx, nom_propre)
                st.download_button(
                    label=f"📝 GENERER L'ORDRE D'APPLICATION : {p_nx}",
                    data=pdf_nx,
                    file_name=f"Ordre_Traitement_{nom_propre}_{p_nx}.pdf",
                    mime="application/pdf"
                )
            
            st.divider()

            # --- 2. ALERTES J-3 OU MESSAGE VERT ---
            limite = auj + pd.Timedelta(days=3)
            alertes = df_p[(df_p[col_date] >= auj) & (df_p[col_date] <= limite)]
            
            if not alertes.empty:
                for _, row in alertes.iterrows():
                    p_name, d_str = str(row.get('Produit', 'Traitement')), row[col_date].strftime('%d/%m/%Y')
                    st.error(f"🚨 **URGENT : Traitement imminent sur {nom_propre} ({d_str})**")
                    pdf_alert = generate_phyto_pdf(p_name, str(row.get('Action', '-')), 
                                                 str(row.get('Propriété', '-')), d_str, nom_propre)
                    st.download_button(label=f"📥 TELECHARGER ORDRE IMMEDIAT ({p_name})", data=pdf_alert, file_name=f"Urgent_{p_name}.pdf", mime="application/pdf")
            else:
                st.success(f"✅ PAS DE TRAITEMENT PREVU à J+3 pour la zone {nom_propre}")
            
        st.subheader(f"📋 Calendrier : {nom_propre}")
        st.dataframe(df_p, use_container_width=True)

# --- TAB 4 : MAINTENANCE ---
with tabs[3]:
    st.header("🚜 Maintenance Matériel")
    if os.path.exists(MATERIEL_FILE):
        xl_m = pd.ExcelFile(MATERIEL_FILE)
        mach = st.selectbox("Machine :", xl_m.sheet_names)
        hrs = st.number_input(f"Heures ({mach})", min_value=0, step=1)
        df_m = pd.read_excel(MATERIEL_FILE, sheet_name=mach, skiprows=6)
        col_h = df_m.columns[0]
        alert = False
        for _, row in df_m.iterrows():
            try:
                f = int(row[col_h]); r = f - (hrs % f)
                if 0 < r <= 10: st.warning(f"⚠️ **Entretien {f}h** dans **{r}h**"); alert = True
                elif (hrs % f) < 5 and hrs > 0: st.error(f"🚨 **URGENCE {f}h !**"); alert = True
            except: continue
        if not alert: st.success("✅ Maintenance a jour.")
        st.dataframe(df_m, use_container_width=True)