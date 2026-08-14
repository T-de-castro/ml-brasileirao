from sqlalchemy import create_engine

DB_URL = "postgresql+psycopg://postgres:Teste55@localhost:5433/futebol_ml"

print(DB_URL)

engine = create_engine(DB_URL)

try:
    with engine.connect() as conn:
        print("Conexão OK!")
except Exception as e:
    print(type(e))
    print(e)