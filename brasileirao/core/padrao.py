nomes_para_limpar = {
    'Botafogo (RJ)': 'Botafogo',
    'RB Bragantino': 'Red Bull Bragantino',
    'Botafogo-RJ': 'Botafogo',
    'Bragantino': 'Red Bull Bragantino',
    'Vitoria': 'Vitória',
    'Atletico-MG': 'Atlético Mineiro',
    'Vasco': 'Vasco da Gama',
    'Sao Paulo': 'São Paulo',
    'Gremio': 'Grêmio',
    'Ath Paranaense'  : 'Athletico',
    'Athletico-PR' : 'Athletico',
    'Atl Goianiense' : 'Atlético Goianiense',
    'Goias' : 'Goiás',
    'Atletico-GO' : 'Atlético Goianiense',
    'Cuiaba' : 'Cuiabá',
    'Ceara' : 'Ceará',
}

mapa_times = {
    'Palmeiras': 1, 
    'Grêmio': 2, 
    'Atlético Mineiro': 3, 
    'Flamengo': 4,
    'Botafogo': 5, 
    'Red Bull Bragantino': 6, 
    'Fluminense': 7, 
    'Athletico': 8,
    'São Paulo': 9, 
    'Internacional': 10, 
    'Fortaleza': 11, 
    'Cuiabá': 12,
    'Corinthians': 13, 
    'Cruzeiro': 14, 
    'Vasco da Gama': 15, 
    'Bahia': 16,
    'América': 26, 
    'Santos': 21, 
    'Goiás': 27, 
    'Coritiba': 28,
    'Criciuma': 29,
    'Atlético Goianiense': 30,
    'Vitória': 31,
    'Juventude': 32,
    'Guarani': 33,
    'Figueirense': 34,
    'Paysandu': 35,
    'Ponte Preta': 36,
    'Parana': 37,
    'Sao Caetano': 38,
    'America-RN': 39,
    'Sport': 40,
    'Nautico': 41,
    'Ipatinga': 42,
    'Portuguesa': 43,
    'Avai': 44,
    'Santo Andre': 45,
    'Barueri': 46,
    'Ceará': 47,
    'Gremio Prudente': 48,
    'America-MG': 49,
    'Chapecoense': 50,
    'Joinville': 51,
    'CSA': 52,
    'Mirassol': 53
}

mapa_colunas = {
    'Data': 'data',
    'ano_temporada': 'ano_temporada',
    'idMandante': 'id_mandante',
    'idVisitante': 'id_visitante',
    'gols_m': 'gols_mandante', 
    'gols_v': 'gols_visitante',
    'Resultado': 'resultado',
    'media_gols_feitos_mandante': 'media_gols_mandante',
    'media_gols_feitos_visitante': 'media_gols_visitante',
    'media_gols_sofridos_visitante': 'media_gols_sofridos_visitante',
    'media_gols_sofridos_mandante': 'media_gols_sofridos_mandante',
    'media5_mandante': 'media5_mandante',
    'media5_visitante': 'media5_visitante',
    'diff_ataque': 'diff_ataque',
    'diff_defesa': 'diff_defesa',
    'vitorias_mandante': 'vitorias_mandante',
    'vitorias_visitante': 'vitorias_visitante',
    'Rodada': 'rodada'   
}

#Função para definir Vitória, Empate e Derrota do mandante
def resultado_mandante(linha):
    if linha['gols_mandante'] > linha['gols_visitante']:
        return 'V'
    elif linha['gols_mandante'] < linha['gols_visitante']:
        return 'D'
    else:
        return 'E'
    
#Função para definir Vitória, Empate e Derrota do visitante
def resultado_visitante(linha):
    if linha['gols_visitante'] > linha['gols_mandante']:
        return 'V'
    elif linha['gols_visitante'] < linha['gols_mandante']:
        return 'D'
    else:
        return 'E'
    
#Função para definir o vencedor da partida
def vencedor(linha):
    if linha['gols_mandante'] > linha['gols_visitante']:
        return linha['mandante']
    elif linha['gols_mandante'] < linha['gols_visitante']:
        return linha['visitante']
    else:
        return 'Empate'