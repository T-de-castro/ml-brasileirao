CREATE DATABASE futebol_ml;

USE futebol_ml;


-- =========================
-- TIMES
-- =========================

CREATE TABLE times (
    id_time INT PRIMARY KEY,
    nome VARCHAR(100),
    sigla VARCHAR(10)
);


-- =========================
-- PARTIDAS
-- =========================

CREATE TABLE partidas (

    id_partida INT PRIMARY KEY,
    id_mandante INT NOT NULL,
    id_visitante INT NOT NULL,
    temporada INT,
    rodada INT,
    data DATE,
    gols_mandante INT,
    gols_visitante INT,
    is_derby BOOLEAN,

    FOREIGN KEY(id_mandante)
        REFERENCES times(id_time),

    FOREIGN KEY(id_visitante)
        REFERENCES times(id_time)

);



-- =========================
-- ESTATÍSTICAS DA PARTIDA
-- =========================

CREATE TABLE estatisticas_partida (

    id_estatistica INT PRIMARY KEY,
    id_partida INT,
    posse_mandante FLOAT,
    posse_visitante FLOAT,
    chutes_mandante INT,
    chutes_visitante INT,
    chutes_gol_mandante INT,
    chutes_gol_visitante INT,
    passes_mandante INT,
    passes_visitante INT,
    escanteios_mandante INT,
    escanteios_visitante INT,
    xg_mandante FLOAT,
    xg_visitante FLOAT,


    FOREIGN KEY(id_partida)
        REFERENCES partidas(id_partida)

);



-- =========================
-- FEATURES PARA ML
-- =========================

CREATE TABLE features (

    id_metrica INT PRIMARY KEY,
    id_partida INT,
    -- Médias ofensivas
    media_gols_mandante FLOAT,
    media_gols_visitante FLOAT,
    -- Últimos 5 jogos
    media5_gols_mandante FLOAT,
    media5_gols_visitante FLOAT,
    -- Defesa
    media5_gols_sofridos_mandante FLOAT,
    media5_gols_sofridos_visitante FLOAT,
    -- Sequência
    seq_sem_derrota_mandante INT,
    seq_sem_derrota_visitante INT,
    -- Posse
    media_posse_mandante FLOAT,
    media_posse_visitante FLOAT,
    -- Estatísticas derivadas
    diff_ataque FLOAT,
    diff_defesa FLOAT,
    diff_xg FLOAT,
    diff_posse FLOAT,
    diff_chutes FLOAT,
    -- Resultado
    resultado_mandante VARCHAR(1),


    FOREIGN KEY(id_partida)
        REFERENCES partidas(id_partida)

);