
def medias_gols(df):

    df = df.sort_values('data')

    df['media_gols_mandante'] = (
        df.groupby('idMandante')['gols_mandante']
        .transform(lambda x: x.shift().expanding().mean())
    )

    df['media_gols_visitante'] = (
        df.groupby('idVisitante')['gols_visitante']
        .transform(lambda x: x.shift().expanding().mean())
    )

    df['media_gols_sofridos_visitante'] = (
        df.groupby('idVisitante')['gols_mandante']
        .transform(lambda x: x.shift().expanding().mean())
    )

    df['media_gols_sofridos_mandante'] = (
        df.groupby('idMandante')['gols_visitante']
        .transform(lambda x: x.shift().expanding().mean())
    )

    return df

def calcular_media_5(df):

    df['media5_gols_mandante'] = (
        df.groupby('idMandante')['gols_mandante']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    df['media5_gols_visitante'] = (
        df.groupby('idVisitante')['gols_visitante']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    df['media5_gols_sofridos_mandante'] = (
        df.groupby('idMandante')['gols_visitante']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    df['media5_gols_sofridos_visitante'] = (
        df.groupby('idVisitante')['gols_mandante']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    return df

def calcular_diferencas(df):

    df['diff_ataque'] = (
        df['media_gols_mandante'] -
        df['media_gols_sofridos_visitante']
    )

    df['diff_defesa'] = (
        df['media_gols_visitante'] -
        df['media_gols_sofridos_mandante']
    )

    return df

def calcular_vitorias(df):

    df['vitorias_mandante'] = (
        df.groupby('idMandante')['resultado_mandante']
        .transform(lambda x: (x.shift() == 'V').cumsum())
    )

    df['vitorias_visitante'] = (
        df.groupby('idVisitante')['resultado_visitante']
        .transform(lambda x: (x.shift() == 'V').cumsum())
    )

    return df

def calcular_pontos_acumulados(df):
    # Pontos: V=3, E=1, D=0
    def pontos(resultado):
        if resultado == 'V':
            return 3
        elif resultado == 'E':
            return 1
        else:
            return 0

    df['pontos_mandante'] = (
        df.groupby('idMandante')['resultado_mandante']
        .transform(lambda x: x.shift().apply(pontos).expanding().sum())
    )

    df['pontos_visitante'] = (
        df.groupby('idVisitante')['resultado_visitante']
        .transform(lambda x: x.shift().apply(pontos).expanding().sum())
    )

    return df

def calcular_media_pontos(df):
    # Média de pontos por jogo
    df['media_pontos_mandante'] = (
        df.groupby('idMandante')['resultado_mandante']
        .transform(lambda x: x.shift().apply(lambda r: 3 if r == 'V' else 1 if r == 'E' else 0).expanding().mean())
    )

    df['media_pontos_visitante'] = (
        df.groupby('idVisitante')['resultado_visitante']
        .transform(lambda x: x.shift().apply(lambda r: 3 if r == 'V' else 1 if r == 'E' else 0).expanding().mean())
    )

    return df

def calcular_sequencias(df):
    # Sequência de vitórias consecutivas
    df['seq_vitorias_mandante'] = (
        df.groupby('idMandante')['resultado_mandante']
        .transform(lambda x: x.shift().groupby((x.shift() != 'V').cumsum()).cumcount() + 1)
    ).where(df.groupby('idMandante')['resultado_mandante'].shift() == 'V', 0)

    df['seq_vitorias_visitante'] = (
        df.groupby('idVisitante')['resultado_visitante']
        .transform(lambda x: x.shift().groupby((x.shift() != 'V').cumsum()).cumcount() + 1)
    ).where(df.groupby('idVisitante')['resultado_visitante'].shift() == 'V', 0)

    # Sequência sem derrotas (vitórias + empates)
    df['seq_sem_derrota_mandante'] = (
        df.groupby('idMandante')['resultado_mandante']
        .transform(lambda x: x.shift().groupby((x.shift() == 'D').cumsum()).cumcount() + 1)
    )

    df['seq_sem_derrota_visitante'] = (
        df.groupby('idVisitante')['resultado_visitante']
        .transform(lambda x: x.shift().groupby((x.shift() == 'D').cumsum()).cumcount() + 1)
    )

    return df

def calcular_tendencias_recentes(df):
    # Média de pontos nos últimos 5 jogos
    df_temp = df.copy()
    df_temp['pontos_mandante_temp'] = df_temp['resultado_mandante'].map({'V': 3, 'E': 1, 'D': 0})
    df_temp['pontos_visitante_temp'] = df_temp['resultado_visitante'].map({'V': 3, 'E': 1, 'D': 0})

    df['tendencia_pontos_mandante'] = (
        df_temp.groupby('idMandante')['pontos_mandante_temp']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    df['tendencia_pontos_visitante'] = (
        df_temp.groupby('idVisitante')['pontos_visitante_temp']
        .transform(lambda x: x.shift().rolling(5).mean())
    )

    return df

def calcular_head_to_head(df):
    # Estatísticas head-to-head: vitórias, empates, derrotas contra o adversário
    df['h2h_vitorias_mandante'] = (
        df.groupby(['idMandante', 'idVisitante'])['resultado_mandante']
        .transform(lambda x: (x.shift() == 'V').cumsum())
    )

    df['h2h_empates'] = (
        df.groupby(['idMandante', 'idVisitante'])['resultado_mandante']
        .transform(lambda x: (x.shift() == 'E').cumsum())
    )

    df['h2h_vitorias_visitante'] = (
        df.groupby(['idMandante', 'idVisitante'])['resultado_visitante']
        .transform(lambda x: (x.shift() == 'V').cumsum())
    )

    return df