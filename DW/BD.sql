-- ============================================================
-- DIMENSÃO: TIMES
-- ============================================================

CREATE TABLE d_times (
    id_time         SERIAL PRIMARY KEY,
    nome            VARCHAR(100) NOT NULL,
    escudo          TEXT,
    sigla           VARCHAR(10) NOT NULL,
    cor_primaria    VARCHAR(20),
    cor_secundaria  VARCHAR(20),
    cor_terciaria   VARCHAR(20),
    uf              CHAR(2),
    cidade          VARCHAR(100),
    id_time_origem  INTEGER UNIQUE,

    CONSTRAINT uk_d_times_nome UNIQUE (nome),
    CONSTRAINT uk_d_times_sigla UNIQUE (sigla)
);

-- ============================================================
-- DIMENSÃO: CALENDÁRIO
-- ============================================================

CREATE TABLE d_calendario (
    id_data       INTEGER PRIMARY KEY,
    data          DATE NOT NULL,
    dia           INTEGER NOT NULL,
    mes           INTEGER NOT NULL,
    nome_mes      VARCHAR(20) NOT NULL,
    ano           INTEGER NOT NULL,
    trimestre     INTEGER NOT NULL,
    dia_semana    VARCHAR(20) NOT NULL,

    CONSTRAINT uk_d_calendario_data UNIQUE (data)
);


-- ============================================================
-- FATO: PARTIDAS
-- ============================================================

CREATE TABLE fato_partidas (
    id_partida           SERIAL PRIMARY KEY,
    temporada             INTEGER NOT NULL,
    rodada                INTEGER NOT NULL,
    id_clube_mandante     INTEGER NOT NULL,
    id_clube_visitante    INTEGER NOT NULL,
    gols_mandante         INTEGER NOT NULL DEFAULT 0,
    gols_visitante        INTEGER NOT NULL DEFAULT 0,
    status                VARCHAR(30) NOT NULL,
    resultado             CHAR(1),
    id_data               INTEGER NOT NULL,

    CONSTRAINT fk_partidas_mandante
        FOREIGN KEY (id_clube_mandante)
        REFERENCES d_times (id_time),

    CONSTRAINT fk_partidas_visitante
        FOREIGN KEY (id_clube_visitante)
        REFERENCES d_times (id_time),

    CONSTRAINT fk_partidas_data
        FOREIGN KEY (id_data)
        REFERENCES d_calendario (id_data),

    CONSTRAINT ck_partidas_gols_mandante
        CHECK (gols_mandante >= 0),

    CONSTRAINT ck_partidas_gols_visitante
        CHECK (gols_visitante >= 0),

    CONSTRAINT ck_partidas_resultado
        CHECK (resultado IN ('V', 'E', 'D') OR resultado IS NULL),

    CONSTRAINT ck_partidas_times_diferentes
        CHECK (id_clube_mandante <> id_clube_visitante)
);


-- ============================================================
-- FATO: PREVISÕES
-- ============================================================

CREATE TABLE fato_previsao (
    id_previsao              SERIAL PRIMARY KEY,
    id_partida               INTEGER NOT NULL,
    prob_vitoria_mandante    DECIMAL(5,2) NOT NULL,
    prob_empate              DECIMAL(5,2) NOT NULL,
    prob_vitoria_visitante   DECIMAL(5,2) NOT NULL,
    modelo                   VARCHAR(100) NOT NULL,
    previsao_resultado       CHAR(1) NOT NULL,
    resultado_real           CHAR(1),
    data_previsao            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_previsao_partida
        FOREIGN KEY (id_partida)
        REFERENCES fato_partidas (id_partida),

    CONSTRAINT ck_prob_mandante
        CHECK (
            prob_vitoria_mandante >= 0
            AND prob_vitoria_mandante <= 100
        ),

    CONSTRAINT ck_prob_empate
        CHECK (
            prob_empate >= 0
            AND prob_empate <= 100
        ),

    CONSTRAINT ck_prob_visitante
        CHECK (
            prob_vitoria_visitante >= 0
            AND prob_vitoria_visitante <= 100
        ),

    CONSTRAINT ck_prob_total
        CHECK (
            prob_vitoria_mandante
            + prob_empate
            + prob_vitoria_visitante
            BETWEEN 99.99 AND 100.01
        ),

    CONSTRAINT ck_previsao_resultado
        CHECK (
            previsao_resultado IN ('V', 'E', 'D')
        ),

    CONSTRAINT ck_resultado_real
        CHECK (
            resultado_real IN ('V', 'E', 'D')
            OR resultado_real IS NULL
        )
);