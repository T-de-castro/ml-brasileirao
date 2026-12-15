-- Data Warehouse do Brasileirao.
-- Execute no banco do DW antes de aplicar dw_procedure.sql.

CREATE TABLE IF NOT EXISTS d_times (
    id_time SERIAL PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    escudo TEXT,
    sigla VARCHAR(10) NOT NULL,
    cor_primaria VARCHAR(20),
    cor_secundaria VARCHAR(20),
    cor_terciaria VARCHAR(20),
    uf CHAR(2),
    cidade VARCHAR(100),
    id_time_origem INTEGER UNIQUE,
    CONSTRAINT uk_d_times_nome UNIQUE (nome),
    CONSTRAINT uk_d_times_sigla UNIQUE (sigla)
);

CREATE TABLE IF NOT EXISTS d_calendario (
    id_data INTEGER PRIMARY KEY,
    data DATE NOT NULL UNIQUE,
    dia INTEGER NOT NULL,
    mes INTEGER NOT NULL,
    nome_mes VARCHAR(20) NOT NULL,
    ano INTEGER NOT NULL,
    trimestre INTEGER NOT NULL,
    dia_semana VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS fato_partidas (
    id_partida INTEGER PRIMARY KEY,
    temporada INTEGER NOT NULL,
    rodada INTEGER NOT NULL,
    id_clube_mandante INTEGER NOT NULL,
    id_clube_visitante INTEGER NOT NULL,
    gols_mandante INTEGER NOT NULL DEFAULT 0,
    gols_visitante INTEGER NOT NULL DEFAULT 0,
    status VARCHAR(30) NOT NULL,
    resultado CHAR(1),
    id_data INTEGER NOT NULL,
    CONSTRAINT fk_partidas_mandante
        FOREIGN KEY (id_clube_mandante) REFERENCES d_times(id_time),
    CONSTRAINT fk_partidas_visitante
        FOREIGN KEY (id_clube_visitante) REFERENCES d_times(id_time),
    CONSTRAINT fk_partidas_data
        FOREIGN KEY (id_data) REFERENCES d_calendario(id_data),
    CONSTRAINT ck_partidas_gols_mandante CHECK (gols_mandante >= 0),
    CONSTRAINT ck_partidas_gols_visitante CHECK (gols_visitante >= 0),
    CONSTRAINT ck_partidas_resultado
        CHECK (resultado IN ('V', 'E', 'D') OR resultado IS NULL),
    CONSTRAINT ck_partidas_times_diferentes
        CHECK (id_clube_mandante <> id_clube_visitante)
);

CREATE TABLE IF NOT EXISTS fato_previsao (
    id_previsao INTEGER PRIMARY KEY,
    id_partida INTEGER NOT NULL,
    prob_vitoria_mandante NUMERIC(5,2) NOT NULL,
    prob_empate NUMERIC(5,2) NOT NULL,
    prob_vitoria_visitante NUMERIC(5,2) NOT NULL,
    modelo VARCHAR(100) NOT NULL,
    previsao_resultado CHAR(1) NOT NULL,
    resultado_real CHAR(1),
    data_previsao TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    gols_mandante_previstos NUMERIC(6,2),
    gols_visitante_previstos NUMERIC(6,2),
    placar_mandante_previsto SMALLINT,
    placar_visitante_previsto SMALLINT,
    previsao_gols_resultado CHAR(1),
    previsao_extra_trees VARCHAR(20),
    previsao_regressao_logistica VARCHAR(20),
    previsao_xgboost VARCHAR(20),
    previsao_arvore_decisao VARCHAR(20),
    previsao_floresta_aleatoria VARCHAR(20),
    previsao_poisson VARCHAR(20),
    CONSTRAINT fk_previsao_partida
        FOREIGN KEY (id_partida) REFERENCES fato_partidas(id_partida),
    CONSTRAINT ck_prob_mandante
        CHECK (prob_vitoria_mandante BETWEEN 0 AND 100),
    CONSTRAINT ck_prob_empate
        CHECK (prob_empate BETWEEN 0 AND 100),
    CONSTRAINT ck_prob_visitante
        CHECK (prob_vitoria_visitante BETWEEN 0 AND 100),
    CONSTRAINT ck_prob_total
        CHECK (
            prob_vitoria_mandante + prob_empate + prob_vitoria_visitante
            BETWEEN 99.99 AND 100.01
        ),
    CONSTRAINT ck_previsao_resultado
        CHECK (previsao_resultado IN ('V', 'E', 'D')),
    CONSTRAINT ck_resultado_real
        CHECK (resultado_real IN ('V', 'E', 'D') OR resultado_real IS NULL)
);

CREATE TABLE IF NOT EXISTS fato_estatisticas_partida (
    id_partida INTEGER PRIMARY KEY,
    posse_mandante NUMERIC(6,2),
    posse_visitante NUMERIC(6,2),
    chutes_mandante INTEGER,
    chutes_visitante INTEGER,
    chutes_gol_mandante INTEGER,
    chutes_gol_visitante INTEGER,
    passes_mandante INTEGER,
    passes_visitante INTEGER,
    passes_certos_mandante INTEGER,
    passes_certos_visitante INTEGER,
    precisao_passes_mandante NUMERIC(6,2),
    precisao_passes_visitante NUMERIC(6,2),
    escanteios_mandante INTEGER,
    escanteios_visitante INTEGER,
    xg_mandante NUMERIC(8,3),
    xg_visitante NUMERIC(8,3),
    chutes_dentro_area_mandante INTEGER,
    chutes_dentro_area_visitante INTEGER,
    chutes_fora_area_mandante INTEGER,
    chutes_fora_area_visitante INTEGER,
    grandes_chances_mandante INTEGER,
    grandes_chances_visitante INTEGER,
    grandes_chances_marcadas_mandante INTEGER,
    grandes_chances_marcadas_visitante INTEGER,
    CONSTRAINT fk_fato_estatisticas_partida
        FOREIGN KEY (id_partida) REFERENCES fato_partidas(id_partida)
        ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS fato_estatisticas_jogador (
    id_partida INTEGER NOT NULL,
    temporada INTEGER NOT NULL,
    id_jogador INTEGER NOT NULL,
    nome_jogador VARCHAR(150),
    id_time INTEGER,
    nome_time VARCHAR(100),
    jogou BOOLEAN NOT NULL,
    gols INTEGER NOT NULL,
    chutes INTEGER NOT NULL,
    chutes_no_alvo INTEGER NOT NULL,
    xg NUMERIC(8,3) NOT NULL,
    passes INTEGER,
    PRIMARY KEY (id_partida, id_jogador)
);

CREATE TABLE IF NOT EXISTS time_partida (
    id_time_partida SERIAL PRIMARY KEY,
    id_time INTEGER NOT NULL,
    tipo VARCHAR(10) NOT NULL,
    id_partida INTEGER NOT NULL,
    CONSTRAINT chk_time_partida_tipo
        CHECK (tipo IN ('mandante', 'visitante')),
    CONSTRAINT fk_time_partida_time
        FOREIGN KEY (id_time) REFERENCES d_times(id_time),
    CONSTRAINT fk_time_partida_partida
        FOREIGN KEY (id_partida) REFERENCES fato_partidas(id_partida)
        ON DELETE CASCADE,
    CONSTRAINT uq_time_partida_partida_tipo UNIQUE (id_partida, tipo),
    CONSTRAINT uq_time_partida_partida_time UNIQUE (id_partida, id_time)
);

CREATE TABLE IF NOT EXISTS log_carga_dw (
    id_carga BIGSERIAL PRIMARY KEY,
    inicio TIMESTAMP NOT NULL,
    fim TIMESTAMP,
    status VARCHAR(30) NOT NULL,
    registros_partidas INTEGER,
    registros_estatisticas INTEGER,
    registros_features INTEGER,
    registros_previsoes INTEGER,
    registros_metricas INTEGER,
    mensagem TEXT
);

CREATE INDEX IF NOT EXISTS idx_fato_partidas_temporada
    ON fato_partidas(temporada);
CREATE INDEX IF NOT EXISTS idx_fato_partidas_data
    ON fato_partidas(id_data);
CREATE INDEX IF NOT EXISTS idx_fato_previsao_partida
    ON fato_previsao(id_partida);
CREATE INDEX IF NOT EXISTS idx_time_partida_time
    ON time_partida(id_time);
