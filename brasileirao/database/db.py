"""
==========================================
Conexão com PostgreSQL
==========================================
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from config import DATABASE_URL


# ==========================================================
# Engine
# ==========================================================

print(DATABASE_URL)
engine = create_engine(
    DATABASE_URL,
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
# Retorna uma sessão do banco
# ==========================================================

def get_session():
    """
    Retorna uma nova sessão do banco.

    Exemplo:
        session = get_session()

        try:
            ...
        finally:
            session.close()
    """
    return SessionLocal()


# ==========================================================
# Retorna apenas a engine
# ==========================================================

def get_engine():
    """
    Retorna a engine SQLAlchemy.

    Útil para Pandas:

        df.to_sql(..., con=get_engine())
    """
    return engine


# ==========================================================
# Testa conexão
# ==========================================================

def test_connection():
    """
    Testa se o banco está acessível.
    """

    try:

        with engine.connect() as conn:
            print("✓ Conectado ao PostgreSQL.")

        return True

    except Exception as e:

        print(f"Erro ao conectar ao banco: {e}")

        return False