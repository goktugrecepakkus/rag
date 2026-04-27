"""
Streamlit Dashboard for the Windows AI Agent — FinTech Edition.
Run with: streamlit run dashboard/app.py
"""
import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import pandas as pd

from agent.core import ask_agent, memory, ConversationMemory
from agent.security import set_role, get_role, read_audit_log
from agent.fraud import analyze_transactions
from agent.tools import get_system_info
from config import OLLAMA_MODEL

import json

# ─── Page Config ──────────────────────────────────────────────────
st.set_page_config(
    page_title="🏦 FinTech AI Agent Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────
st.markdown("""
<style>
    /* Dark theme overrides */
    .stApp {
        background: linear-gradient(135deg, #0f0c29, #302b63, #24243e);
    }
    
    .main-header {
        text-align: center;
        padding: 1rem;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        border-radius: 12px;
        margin-bottom: 1.5rem;
        color: white;
    }
    
    .metric-card {
        background: rgba(255,255,255,0.05);
        border: 1px solid rgba(255,255,255,0.1);
        border-radius: 12px;
        padding: 1rem;
        text-align: center;
        backdrop-filter: blur(10px);
    }
    
    .risk-high { color: #ff4757; font-weight: bold; }
    .risk-medium { color: #ffa502; font-weight: bold; }
    .risk-low { color: #2ed573; font-weight: bold; }
    
    .stChatMessage {
        border-radius: 12px;
    }
</style>
""", unsafe_allow_html=True)

# ─── Sidebar ─────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Ayarlar")
    
    role = st.selectbox(
        "🔐 Rol Seçimi",
        ["viewer", "analyst", "admin"],
        index=2,
        help="Rolünüz hangi araçlara erişebileceğinizi belirler."
    )
    set_role(role)
    
    role_badges = {
        "viewer": "👁️ Viewer — Salt Okunur",
        "analyst": "📊 Analyst — Analiz + Şifreleme",
        "admin": "🔑 Admin — Tam Yetki"
    }
    st.info(role_badges[role])
    
    st.markdown(f"**Model:** `{OLLAMA_MODEL}`")
    
    st.divider()
    
    if st.button("🗑️ Sohbet Hafızasını Temizle", use_container_width=True):
        memory.clear()
        if "chat_messages" in st.session_state:
            st.session_state.chat_messages = []
        st.success("Hafıza temizlendi!")
    
    st.divider()
    st.markdown("### 📈 Sistem Durumu")
    try:
        sys_info = json.loads(get_system_info())
        col1, col2 = st.columns(2)
        col1.metric("CPU", f"{sys_info['cpu_pct']}%")
        col2.metric("RAM", f"{sys_info['ram_pct']}%")
        st.metric("Disk", f"{sys_info['disk_pct']}%")
    except Exception:
        st.warning("Sistem bilgisi alınamadı.")

# ─── Main Content ────────────────────────────────────────────────
st.markdown('<div class="main-header"><h1>🏦 FinTech AI Agent Dashboard</h1><p>Powered by Ollama • ReAct Loop • Advanced Fraud Detection</p></div>', unsafe_allow_html=True)

tab_chat, tab_fraud, tab_audit = st.tabs(["💬 Chat", "🔍 Fraud Analiz", "📋 Audit Log"])

# ─── Tab 1: Chat ─────────────────────────────────────────────────
with tab_chat:
    # Initialize chat history
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    
    # Display chat history
    for msg in st.session_state.chat_messages:
        with st.chat_message(msg["role"], avatar="🧑‍💻" if msg["role"] == "user" else "🤖"):
            st.markdown(msg["content"])
    
    # Chat input
    if prompt := st.chat_input("Mesajınızı yazın... (örn: 'İşlemleri analiz et')"):
        # Add user message
        st.session_state.chat_messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="🧑‍💻"):
            st.markdown(prompt)
        
        # Get agent response
        with st.chat_message("assistant", avatar="🤖"):
            with st.spinner("Agent düşünüyor..."):
                try:
                    response = ask_agent(prompt)
                    st.markdown(response)
                    st.session_state.chat_messages.append({"role": "assistant", "content": response})
                except Exception as e:
                    st.error(f"Hata: {e}")

# ─── Tab 2: Fraud Analysis ───────────────────────────────────────
with tab_fraud:
    st.markdown("### 📊 İşlem Analizi")
    
    col_upload, col_sample = st.columns([2, 1])
    
    with col_upload:
        uploaded_file = st.file_uploader(
            "CSV dosyası yükleyin",
            type=["csv", "xlsx"],
            help="İşlem verilerinizi buraya sürükleyin."
        )
    
    with col_sample:
        use_sample = st.button("📁 Örnek Veriyi Kullan", use_container_width=True)
    
    target_file = None
    
    if uploaded_file is not None:
        # Save uploaded file temporarily
        target_file = os.path.join("data", uploaded_file.name)
        with open(target_file, "wb") as f:
            f.write(uploaded_file.getvalue())
    elif use_sample:
        target_file = "data/sample_transactions.csv"
    
    if target_file and os.path.exists(target_file):
        st.divider()
        
        # Show raw data
        if target_file.endswith('.csv'):
            df = pd.read_csv(target_file)
        else:
            df = pd.read_excel(target_file)
        
        with st.expander("📋 Ham Veri", expanded=False):
            st.dataframe(df, use_container_width=True)
        
        # Run analysis
        with st.spinner("Fraud analizi yapılıyor..."):
            result = analyze_transactions(target_file)
        
        # Display results
        st.markdown("### 📈 Analiz Sonuçları")
        st.code(result, language="text")
        
        # Visual charts
        if 'risk_score' not in df.columns:
            # Re-run to get scores (the function modifies df in-place but we need it here)
            from agent.fraud import _resolve_path, _load_dataframe
            from agent.fraud import (
                _rule_high_amount, _rule_risky_category, _rule_foreign_country,
                _rule_night_transaction, _rule_rapid_sequence,
                _rule_duplicate_amount, _rule_impossible_travel
            )
            avg = df['amount'].mean()
            rapid = _rule_rapid_sequence(df)
            dup = _rule_duplicate_amount(df)
            travel = _rule_impossible_travel(df)
            scores = []
            for idx, row in df.iterrows():
                s = (_rule_high_amount(row, avg) + _rule_risky_category(row) +
                     _rule_foreign_country(row) + _rule_night_transaction(row) +
                     rapid.get(idx, 0) + dup.get(idx, 0) + travel.get(idx, 0))
                scores.append(min(s, 100))
            df['risk_score'] = scores
        
        col_chart1, col_chart2 = st.columns(2)
        
        with col_chart1:
            st.markdown("#### Risk Dağılımı")
            risk_dist = pd.DataFrame({
                'Kategori': ['🟢 Düşük (≤30)', '🟡 Orta (31-60)', '🔴 Yüksek (>60)'],
                'Sayı': [
                    len(df[df['risk_score'] <= 30]),
                    len(df[(df['risk_score'] > 30) & (df['risk_score'] <= 60)]),
                    len(df[df['risk_score'] > 60])
                ]
            })
            st.bar_chart(risk_dist.set_index('Kategori'))
        
        with col_chart2:
            st.markdown("#### Kategoriye Göre İşlemler")
            cat_counts = df['category'].value_counts()
            st.bar_chart(cat_counts)

# ─── Tab 3: Audit Log ────────────────────────────────────────────
with tab_audit:
    st.markdown("### 📋 Denetim Günlüğü")
    
    if st.button("🔄 Yenile", key="refresh_audit"):
        pass  # Forces re-run
    
    audit_content = read_audit_log()
    
    if audit_content.strip() == "Audit log is empty.":
        st.info("Henüz denetim kaydı yok.")
    else:
        lines = audit_content.strip().split('\n')
        st.metric("Toplam Kayıt", len(lines))
        
        # Show as a table
        records = []
        for line in lines:
            records.append({"Kayıt": line.strip()})
        
        st.dataframe(pd.DataFrame(records), use_container_width=True)
        
        # Raw log
        with st.expander("📄 Ham Log"):
            st.code(audit_content, language="text")
