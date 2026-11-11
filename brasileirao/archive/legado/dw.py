import pandas as pd
from sqlalchemy import create_engine

engine_origem = create_engine('postgresql://postgres:Teste55@localhost:5432/teste_tcc')
engine_dw = create_engine('postgresql://postgres:Teste55@localhost:5432/dw_teste_tcc')



mapa_times = {
    'Palmeiras': 1, 'Grêmio': 2, 'Atlético Mineiro': 3, 'Flamengo': 4,
    'Botafogo': 5, 'Bragantino': 6, 'Fluminense': 7, 'Ath Paranaense': 8,
    'São Paulo': 9, 'Internacional': 10, 'Fortaleza': 11, 'Cuiabá': 12,
    'Corinthians': 13, 'Cruzeiro': 14, 'Vasco da Gama': 15, 'Bahia': 16,
    'Vitória': 17, 'Juventude': 18, 'Criciúma': 19, 'Atl Goianiense': 20
}

df_times = pd.DataFrame(list(mapa_times.items()), columns=['time', 'id_time'])

dw_times = pd.read_sql("SELECT * FROM dim_time", engine_dw)

if dw_times.empty:
    df_times.to_sql('dim_time', con=engine_dw, if_exists='replace', index=False)

query = "SELECT DISTINCT data FROM partidas"

df_datas = pd.read_sql(query, engine_origem)
df_datas['data'] = pd.to_datetime(df_datas['data']).dt.date

dim_data = pd.DataFrame()
dim_data['data_id'] = df_datas['data']

# Extraindo as partes (O "split" inteligente do Pandas)
dim_data['dia'] = pd.to_datetime(df_datas['data']).dt.day
dim_data['mes'] = pd.to_datetime(df_datas['data']).dt.month
dim_data['ano'] = pd.to_datetime(df_datas['data']).dt.year

# Adicionando nomes em português para o Power BI
meses_pt = {
    1: 'Janeiro', 2: 'Fevereiro', 3: 'Março', 4: 'Abril', 5: 'Maio', 6: 'Junho',
    7: 'Julho', 8: 'Agosto', 9: 'Setembro', 10: 'Outubro', 11: 'Novembro', 12: 'Dezembro'
}
dim_data['mes_nome'] = dim_data['mes'].map(meses_pt)

dw_datas = pd.read_sql("SELECT * FROM dim_data", engine_dw)

if dw_datas.empty:
    # 4. Salvando no PostgreSQL
    dim_data.to_sql('dim_data', con=engine_dw, if_exists='replace', index=False)


#Criar a tabela fato:
df = pd.read_sql("SELECT * FROM partidas", engine_origem)

dw_partidas = pd.read_sql("SELECT * FROM fato_partidas", engine_dw)

if dw_partidas.empty or dw_partidas.shape[0] < df.shape[0]:
    df.to_sql('fato_partidas', con=engine_dw, if_exists='replace', index=False)
