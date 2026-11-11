import pandas as pd
from db_connect import get_engine
from core.metricas import (medias_gols, calcular_media_5, calcular_diferencas, calcular_vitorias)
from core.padrao import (nomes_para_limpar, mapa_times, mapa_colunas, resultado_mandante, resultado_visitante, vencedor)

engine = get_engine()

#Importando o arquivo que não tem cabeçalho (header=None)
df_2024 = pd.read_csv('Brasileirao.csv', header=None)

#Definindo os nomes das colunas
df_2024.columns = ['data', 'Horário', 'Mandante', 'Placar', 'Visitante', 'Público', 'Estádio']

df_2024.columns = df_2024.columns.str.lower()

#Limpa as colunas, deixando somente: data, mandante, placas e visitante
df_2024.drop(columns=
             ['horário', 
              'estádio', 
              'público', 
              ], inplace=True)

#Criando as colunas de gols do mandante e visitante a partir da coluna 'Placar', separada por '–'
df_2024[['gols_mandante', 'gols_visitante']] = df_2024['placar'].str.split('–', expand=True)

# Converter para número
df_2024['gols_mandante'] = df_2024['gols_mandante'].astype(int)
df_2024['gols_visitante'] = df_2024['gols_visitante'].astype(int)

#Altera os nomes dos times para o padrão
df_2024['mandante'] = df_2024['mandante'].replace(nomes_para_limpar)
df_2024['visitante'] = df_2024['visitante'].replace(nomes_para_limpar)

#Aplicar o map para as colunas de mandante e visitante
df_2024['idMandante'] = df_2024['mandante'].map(mapa_times)
df_2024['idVisitante'] = df_2024['visitante'].map(mapa_times)

#Mudar as colunas de ID para INT e a coluna de data para datetime
df_2024['idMandante'] = df_2024['idMandante'].astype('Int64')
df_2024['idVisitante'] = df_2024['idVisitante'].astype('Int64')
df_2024['data'] = pd.to_datetime(df_2024['data'], dayfirst=True)

#Aplicando as funções criadas de vitória, empate e derrota
df_2024['vencedor'] = df_2024.apply(vencedor, axis=1)
df_2024['resultado_mandante'] = df_2024.apply(resultado_mandante, axis=1)
df_2024['resultado_visitante'] = df_2024.apply(resultado_visitante, axis=1)

df_2024['rodada'] = (df_2024.index // 10) + 1

df_2024['ano_temporada'] = 2024

df_2024 = df_2024.sort_values(['data', 'rodada'])

# df_2024 = medias_gols(df_2024)
# df_2024 = calcular_media_5(df_2024)  
# df_2024 = calcular_diferencas(df_2024)
# df_2024 = calcular_vitorias(df_2024)   

#Renomear as colunas com o mapa
df_2024 = df_2024.rename(columns=mapa_colunas)

# #Determinar quais são as tabelas do banco
# colunas_banco = ['data', 'ano_temporada', 'id_mandante', 'id_visitante', 'gols_mandante', 'gols_visitante', 'resultado', 'rodada']

# #Criar um novo DataFrame apenas com as colunas que serão inseridas no banco de dados
# df_banco = df_2024[colunas_banco]

# #registros_vazios = df_2024[df_2024.isnull().any(axis=1)]

# #print("Linhas com algum valor vazio:")
# #print(registros_vazios)

# #df_banco.to_sql('partidas', con=engine, if_exists='append', index=False)


