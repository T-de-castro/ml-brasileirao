import re
import unicodedata
from pathlib import Path

import pandas as pd
from core.metricas import (medias_gols, calcular_media_5, calcular_diferencas, calcular_vitorias, calcular_pontos_acumulados, calcular_media_pontos, calcular_sequencias, calcular_tendencias_recentes, calcular_head_to_head)
from core.padrao import (nomes_para_limpar, mapa_times, vencedor, resultado_mandante, resultado_visitante)

ROOT_DIR = Path(__file__).resolve().parent
df_2025 = pd.read_csv(ROOT_DIR / 'data' / 'Brasileiro 2025.csv')
partida_ids = df_2025['ID'].astype(int)

df_2025.columns = df_2025.columns.str.lower()

df_2025.drop(columns=
             ['id', 
              'mandante_estado', 
              'visitante_estado', 
              'arrecadacao', 
              'tecnico_visitante', 
              'arena', 
              'formacao_mandante',
              'formacao_visitante',
              'tecnico_mandante',
              'vencedor',
              'hora' 
              ], inplace=True)

df_2025.columns = ['rodada', 'data', 'mandante', 'visitante', 'gols_mandante', 'gols_visitante']

df_2025['mandante'] = df_2025['mandante'].replace(nomes_para_limpar)
df_2025['visitante'] = df_2025['visitante'].replace(nomes_para_limpar)

#Aplicar o map para as colunas de mandante e visitante
df_2025['idMandante'] = df_2025['mandante'].map(mapa_times)
df_2025['idVisitante'] = df_2025['visitante'].map(mapa_times)

#Mudas as colunas de ID para INT
df_2025['idMandante'] = df_2025['idMandante'].astype('Int64')
df_2025['idVisitante'] = df_2025['idVisitante'].astype('Int64')
df_2025['data'] = pd.to_datetime(df_2025['data'], dayfirst=True)


def _chave_time(nome):
    nome = nomes_para_limpar.get(str(nome).strip(), str(nome).strip())
    nome = unicodedata.normalize('NFKD', nome)
    return ''.join(char for char in nome if not unicodedata.combining(char)).lower()


def _adicionar_medias_estatisticas(df):
    estatisticas = pd.read_csv(ROOT_DIR / 'data' / 'Estatisticas.csv', encoding='utf-8')
    estatisticas['clube_chave'] = estatisticas['clube'].map(_chave_time)
    for coluna in ['chutes', 'passes', 'escanteios', 'faltas', 'cartao_amarelo', 'impedimentos']:
        estatisticas[coluna] = pd.to_numeric(estatisticas[coluna], errors='coerce')

    linhas = []
    for indice, partida_id in enumerate(partida_ids):
        partida = estatisticas[estatisticas['partida_id'] == partida_id]
        mandante = _chave_time(df.iloc[indice]['mandante'])
        visitante = _chave_time(df.iloc[indice]['visitante'])
        valores = {'partida_id': partida_id}
        for coluna in ['chutes', 'passes', 'escanteios', 'faltas', 'cartao_amarelo', 'impedimentos']:
            por_time = partida.set_index('clube_chave')[coluna]
            valores[f'estat_{coluna}_mandante'] = por_time.get(mandante)
            valores[f'estat_{coluna}_visitante'] = por_time.get(visitante)
        linhas.append(valores)

    estatisticas_partidas = pd.DataFrame(linhas)
    df = df.copy()
    df['partida_id'] = partida_ids.values
    df = df.merge(estatisticas_partidas, on='partida_id', how='left', validate='one_to_one')
    df = df.sort_values(['data', 'rodada', 'partida_id']).copy()

    for coluna in ['chutes', 'passes', 'escanteios', 'faltas', 'cartao_amarelo', 'impedimentos']:
        for lado, equipe in [('mandante', 'idMandante'), ('visitante', 'idVisitante')]:
            df[f'media_estat_{coluna}_{lado}'] = (
                df.groupby(equipe)[f'estat_{coluna}_{lado}']
                .transform(lambda valores: valores.shift().expanding().mean())
            )
    return df
    
#Aplicando as funções criadas de vitória, empate e derrota
df_2025['vencedor'] = df_2025.apply(vencedor, axis=1)
df_2025['resultado_mandante'] = df_2025.apply(resultado_mandante, axis=1)
df_2025['resultado_visitante'] = df_2025.apply(resultado_visitante, axis=1)

df_2025['rodada'] = (df_2025.index // 10) + 1

df_2025['ano_temporada'] = df_2025['data'].dt.year

df_2025 = _adicionar_medias_estatisticas(df_2025)

df_2023 = df_2025.sort_values(['data', 'rodada'])

df_2025 = medias_gols(df_2025)
df_2025 = calcular_media_5(df_2025)
df_2025 = calcular_diferencas(df_2025)
df_2025 = calcular_vitorias(df_2025)
df_2025 = calcular_pontos_acumulados(df_2025)
df_2025 = calcular_media_pontos(df_2025)
df_2025 = calcular_sequencias(df_2025)
df_2025 = calcular_tendencias_recentes(df_2025)
df_2025 = calcular_head_to_head(df_2025)

# print(df_2025.columns.tolist())
# print(df_2025)

# #Renomear as colunas com o mapa
# df_2025 = df_2025.rename(columns=mapa_colunas)

# #Determinar quais são as tabelas do banco
# colunas_banco = ['data', 'ano_temporada', 'id_mandante', 'id_visitante', 'gols_mandante', 'gols_visitante', 'resultado', 'rodada']

# #Criar um novo DataFrame apenas com as colunas que serão inseridas no banco de dados
# df_banco = df_2025[colunas_banco]

# #registros_vazios = df_2025[df_2025.isnull().any(axis=1)]

# #print("Linhas com algum valor vazio:")
# #print(registros_vazios)

# df_banco.to_sql('partidas', con=engine, if_exists='append', index=False)
