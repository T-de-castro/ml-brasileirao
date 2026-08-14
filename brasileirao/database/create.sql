-- ==========================================
-- BANCO OPERACIONAL - TCC Futebol ML
-- PostgreSQL
-- ==========================================

DROP TABLE IF EXISTS features CASCADE;
DROP TABLE IF EXISTS estatisticas_partida CASCADE;
DROP TABLE IF EXISTS partidas CASCADE;
DROP TABLE IF EXISTS times CASCADE;

-- ==========================================
-- TABELA TIMES
-- ==========================================

CREATE TABLE times (
    id_time INTEGER PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    sigla VARCHAR(10)
);

-- ==========================================
-- TABELA PARTIDAS
-- ==========================================

CREATE TABLE partidas (

    id_partida INTEGER PRIMARY KEY,
    temporada INTEGER NOT NULL,
    rodada INTEGER NOT NULL,
    data TIMESTAMP NOT NULL,
    id_mandante INTEGER NOT NULL,
    id_visitante INTEGER NOT NULL,
    gols_mandante SMALLINT,
    gols_visitante SMALLINT,
    is_derby BOOLEAN DEFAULT FALSE,
    CONSTRAINT fk_partida_mandante
        FOREIGN KEY (id_mandante)
        REFERENCES times(id_time),
    CONSTRAINT fk_partida_visitante
        FOREIGN KEY (id_visitante)
        REFERENCES times(id_time),
    CONSTRAINT chk_gols_mandante
        CHECK (gols_mandante >= 0),
    CONSTRAINT chk_gols_visitante
        CHECK (gols_visitante >= 0)

);

-- ==========================================
-- TABELA ESTATÍSTICAS
-- ==========================================

CREATE TABLE estatisticas_partida (

    id_estatistica SERIAL PRIMARY KEY,
    id_partida INTEGER UNIQUE NOT NULL,
    posse_mandante NUMERIC(5,2),
    posse_visitante NUMERIC(5,2),
    chutes_mandante SMALLINT,
    chutes_visitante SMALLINT,
    chutes_gol_mandante SMALLINT,
    chutes_gol_visitante SMALLINT,
    passes_mandante SMALLINT,
    passes_visitante SMALLINT,
    escanteios_mandante SMALLINT,
    escanteios_visitante SMALLINT,
    xg_mandante NUMERIC(6,3),
    xg_visitante NUMERIC(6,3),
    CONSTRAINT fk_estatisticas_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

-- ==========================================
-- TABELA FEATURES
-- ==========================================

CREATE TABLE features (

    id_metrica SERIAL PRIMARY KEY,
    id_partida INTEGER UNIQUE NOT NULL,
    media_gols_mandante NUMERIC(6,3),
    media_gols_visitante NUMERIC(6,3),
    media_5gols_mandante NUMERIC(6,3),
    media_5gols_visitante NUMERIC(6,3),
    media_5gols_sofridos_mandante NUMERIC(6,3),
    media_5gols_sofridos_visitante NUMERIC(6,3),
    media_posse_mandante NUMERIC(6,3),
    media_posse_visitante NUMERIC(6,3),
    media_xg_mandante NUMERIC(6,3),
    media_xg_visitante NUMERIC(6,3),
    seq_sem_derrota_mandante INTEGER,
    seq_sem_derrota_visitante INTEGER,
    diff_ataque NUMERIC(6,3),
    diff_defesa NUMERIC(6,3),
    diff_posse NUMERIC(6,3),
    diff_xg NUMERIC(6,3),
    diff_chutes NUMERIC(6,3),
    CONSTRAINT fk_features_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

-- ==========================================
-- ÍNDICES
-- ==========================================

CREATE INDEX idx_partidas_temporada
ON partidas(temporada);
CREATE INDEX idx_partidas_data
ON partidas(data);
CREATE INDEX idx_partidas_rodada
ON partidas(rodada);
CREATE INDEX idx_partidas_mandante
ON partidas(id_mandante);
CREATE INDEX idx_partidas_visitante
ON partidas(id_visitante);
CREATE INDEX idx_features_partida
ON features(id_partida);
CREATE INDEX idx_estatisticas_partida
ON estatisticas_partida(id_partida);

-- ==========================================
-- TABELA PREVISOES
-- ==========================================

CREATE TABLE previsoes (

    id_previsao SERIAL PRIMARY KEY,

    id_partida INTEGER UNIQUE NOT NULL,

    data_previsao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    prob_mandante NUMERIC(6,4),

    prob_empate NUMERIC(6,4),

    prob_visitante NUMERIC(6,4),

    classe_prevista VARCHAR(20),

    modelo VARCHAR(100),

    CONSTRAINT fk_previsao_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

CREATE INDEX idx_previsoes_partida
ON previsoes(id_partida);