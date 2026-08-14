"""
==========================================
Configurações do Projeto Futebol ML
==========================================
"""

import os
from dotenv import load_dotenv

load_dotenv()

# ==========================================================
# API BSD
# ==========================================================

API_BASE_URL = "https://sports.bzzoiro.com/api/v2"

API_TOKEN = os.getenv("BSD_API_TOKEN")

# Quantidade máxima de partidas por requisição
PAGE_SIZE = 50

# Campeonato Brasileiro Série A
LEAGUE_ID = 9

# Primeira temporada disponível
FIRST_SEASON = 2018


# ==========================================================
# Banco PostgreSQL
# ==========================================================

DB_HOST = "localhost"

DB_PORT = 5433

DB_NAME = "futebol_ml"

DB_USER = "postgres"

DB_PASSWORD = "Teste55"

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)


# ==========================================================
# Machine Learning
# ==========================================================

RANDOM_STATE = 42

TEST_YEAR = 2025

TRAIN_START_YEAR = 2018

TRAIN_END_YEAR = 2024


# ==========================================================
# Feature Engineering
# ==========================================================

LAST_MATCHES = 5


# ==========================================================
# Sincronização
# ==========================================================

SYNC_ONLY_NEW_MATCHES = True

SYNC_FINISHED_ONLY = True


# ==========================================================
# Logs
# ==========================================================

LOG_LEVEL = "INFO"


# ==========================================================
# Power BI
# ==========================================================

EXPORT_PREDICTIONS = True