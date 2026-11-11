import pandas as pd
from db_connect import get_engine
from core.metricas import (medias_gols, calcular_media_5, calcular_diferencas, calcular_vitorias)
from core.padrao import (mapa_times, mapa_colunas, resultado_mandante, resultado_visitante, vencedor)

#Conexão com o banco de dados
engine = get_engine()

df_2023 = pd.read_csv('data/Brasileiro 2023.csv', encoding='latin1', sep=';')

#Deixa todas as colunas em letras minúsculas para padronizar
df_2023.columns = df_2023.columns.str.lower()

#Limpa as colunas, deixando somente: rodada, data, mandante, gols_mandante, gols_visitante, visitante
df_2023.drop(columns=
             ['partida',
              'turno', 
              'uf_mandante', 
              'uf_visitante', 
              'estadio', 
              'cidade', 
              'uf', 
              'hora'
              ], inplace=True)

#Renomear as colunas para o padrão
df_2023.columns = ['rodada', 'data', 'mandante', 'gols_mandante', 'gols_visitante',
                    'visitante']

#Aplicar o map para as colunas de mandante e visitante
df_2023['idMandante'] = df_2023['mandante'].map(mapa_times)
df_2023['idVisitante'] = df_2023['visitante'].map(mapa_times)

#Mudar as colunas de ID para INT e a coluna de data para datetime
df_2023['idMandante'] = df_2023['idMandante'].astype('Int64')
df_2023['idVisitante'] = df_2023['idVisitante'].astype('Int64')
df_2023['data'] = pd.to_datetime(df_2023['data'], dayfirst=True)

#Aplicando as funções criadas de vitória, empate e derrota
df_2023['vencedor'] = df_2023.apply(vencedor, axis=1)
df_2023['resultado_mandante'] = df_2023.apply(resultado_mandante, axis=1)
df_2023['resultado_visitante'] = df_2023.apply(resultado_visitante, axis=1)

df_2023['ano_temporada'] = 2023

df_2023 = df_2023.sort_values(['data', 'rodada'])

# df_2023 = medias_gols(df_2023)
# df_2023 = calcular_media_5(df_2023)
# df_2023 = calcular_diferencas(df_2023)
# df_2023 = calcular_vitorias(df_2023)

# df_2023 = df_2023.fillna(0)

df_2023 = df_2023.rename(columns=mapa_colunas)
