"""
==========================================
Conexão com PostgreSQL
==========================================
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL, DW_DATABASE_URL


# ==========================================================
# Engine Banco Operacional
# ==========================================================

print(DATABASE_URL)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)


# ==========================================================
# Engine Data Warehouse
# ==========================================================

print(DW_DATABASE_URL)

dw_engine = create_engine(
    DW_DATABASE_URL,
    pool_pre_ping=True,
    echo=False
)


# ==========================================================
# Session Factory
# ==========================================================

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# ==========================================================
# Retorna uma sessão do banco operacional
# ==========================================================

def get_session():
    return SessionLocal()


# ==========================================================
# Retorna engine do banco operacional
# ==========================================================

def get_engine():
    return engine


# ==========================================================
# Retorna engine do DW
# ==========================================================

def get_dw_engine():
    return dw_engine


# ==========================================================
# Testa conexão
# ==========================================================

def test_connection():

    try:

        with engine.connect() as conn:

            print("Conectado ao PostgreSQL.")

        return True

    except Exception as e:

        print(f"Erro ao conectar ao banco: {e}")

        return False