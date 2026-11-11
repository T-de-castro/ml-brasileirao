"""
==========================================
Configurações do Projeto Futebol ML
==========================================
"""

import os
from datetime import date
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent
DATA_DIR = ROOT_DIR / "data"
MODEL_DIR = ROOT_DIR / "models"

load_dotenv(ROOT_DIR / ".env")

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
DB_DW_NAME = "dw_futebol_ml"
DB_USER = "postgres"
DB_PASSWORD = "Teste55"

DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
)

DW_DATABASE_URL = (
    f"postgresql+psycopg://"
    f"{DB_USER}:{DB_PASSWORD}"
    f"@{DB_HOST}:{DB_PORT}/{DB_DW_NAME}"
)


# ==========================================================
# Machine Learning
# ==========================================================

RANDOM_STATE = 42

TEST_YEAR = 2025

ML_ENV = os.getenv("ML_ENV", "development").lower()
CURRENT_SEASON = int(os.getenv("CURRENT_SEASON", str(date.today().year)))

TRAIN_START_YEAR = 2020

TRAIN_END_YEAR = 2024

# Configuração de fallback para backtests históricos sem seleção automática.
BEST_PRODUCTION_MODEL = "Extra Trees"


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