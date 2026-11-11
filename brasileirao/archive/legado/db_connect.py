from sqlalchemy import create_engine

USER = 'postgres'
PASSWORD = 'Teste55'
HOST = 'localhost'
PORT = '5432'
DB_NAME = 'teste_tcc'

def get_engine():
    engine = create_engine(
        f'postgresql://{USER}:{PASSWORD}@{HOST}:{PORT}/{DB_NAME}'
    )
    return engine