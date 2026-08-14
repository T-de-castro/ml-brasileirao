"""
==========================================
Sistema Futebol ML
Interface Streamlit
==========================================
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from etl.processor import ETLProcessor
from etl.features import FeaturesGenerator
from ml.train import Trainer
from ml.predict import Predictor


st.set_page_config(

    page_title="Futebol ML",

    page_icon="⚽",

    layout="wide"

)


st.title("⚽ Futebol ML")

st.write("Sistema de sincronização e treinamento do modelo.")


# ============================================
# Temporada
# ============================================

temporada = st.number_input(

    "Temporada",

    min_value=2018,

    max_value=2035,

    value=2025

)

if temporada == 2026:
    season_id = 28
elif temporada == 2025:
    season_id = 29
elif temporada == 2024:
    season_id = 30
elif temporada == 2023:
    season_id = 31
elif temporada == 2022:
    season_id = 32
elif temporada == 2021:
    season_id = 33
elif temporada == 2020:
    season_id = 212
elif temporada == 2019:
    season_id = 34
elif temporada == 2018:
    season_id = 35

col1, col2 = st.columns(2)

col3, col4 = st.columns(2)


# ============================================
# API
# ============================================

with col1:

    if st.button("🔄 Sincronizar API", use_container_width=True):

        with st.spinner("Sincronizando..."):

            processor = ETLProcessor()

            processor.sync_season(season_id)

        st.success("Sincronização concluída.")


# ============================================
# FEATURES
# ============================================

with col2:

    if st.button("🧮 Gerar Features", use_container_width=True):

        with st.spinner("Calculando Features..."):

            generator = FeaturesGenerator()

            df = generator.generate()

            generator.save(df)

        st.success("Features atualizadas.")


# ============================================
# IA
# ============================================

with col3:

    if st.button("🧠 Treinar Modelo", use_container_width=True):

        with st.spinner("Treinando IA..."):

            trainer = Trainer()

            trainer.train()

        st.success("Treinamento concluído.")


# ============================================
# PREVISÕES
# ============================================

with col4:

    if st.button("📈 Atualizar Previsões", use_container_width=True):

        with st.spinner("Gerando previsões..."):

            predictor = Predictor()

            predictor.predict()

        st.success("Previsões atualizadas.")