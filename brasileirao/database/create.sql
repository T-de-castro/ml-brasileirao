-- ==========================================
-- BANCO OPERACIONAL - TCC Futebol ML
-- PostgreSQL
-- ==========================================

-- ==========================================
-- TABELA TIMES
-- ==========================================

CREATE TABLE IF NOT EXISTS times (
    id_time INTEGER PRIMARY KEY,
    nome VARCHAR(100) NOT NULL,
    sigla VARCHAR(10)
);

-- ==========================================
-- TABELA PARTIDAS
-- ==========================================

CREATE TABLE IF NOT EXISTS partidas (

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

CREATE TABLE IF NOT EXISTS estatisticas_partida (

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
    faltas_mandante SMALLINT,
    faltas_visitante SMALLINT,
    cartoes_amarelos_mandante SMALLINT,
    cartoes_amarelos_visitante SMALLINT,
    cartoes_vermelhos_mandante SMALLINT,
    cartoes_vermelhos_visitante SMALLINT,
    impedimentos_mandante SMALLINT,
    impedimentos_visitante SMALLINT,
    precisao_passes_mandante NUMERIC(6,3),
    precisao_passes_visitante NUMERIC(6,3),
    passes_certos_mandante DOUBLE PRECISION,
    passes_certos_visitante DOUBLE PRECISION,
    precisao_passes_api_mandante DOUBLE PRECISION,
    precisao_passes_api_visitante DOUBLE PRECISION,
    chutes_dentro_area_mandante DOUBLE PRECISION,
    chutes_dentro_area_visitante DOUBLE PRECISION,
    chutes_fora_area_mandante DOUBLE PRECISION,
    chutes_fora_area_visitante DOUBLE PRECISION,
    grandes_chances_mandante DOUBLE PRECISION,
    grandes_chances_visitante DOUBLE PRECISION,
    grandes_chances_marcadas_mandante DOUBLE PRECISION,
    grandes_chances_marcadas_visitante DOUBLE PRECISION,
    CONSTRAINT fk_estatisticas_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

CREATE TABLE IF NOT EXISTS estatisticas_jogador (
    id_partida INTEGER NOT NULL,
    temporada INTEGER NOT NULL,
    id_jogador INTEGER NOT NULL,
    nome_jogador VARCHAR(150),
    id_time INTEGER,
    nome_time VARCHAR(100),
    jogou BOOLEAN NOT NULL DEFAULT TRUE,
    gols INTEGER NOT NULL DEFAULT 0,
    chutes INTEGER NOT NULL DEFAULT 0,
    chutes_no_alvo INTEGER NOT NULL DEFAULT 0,
    xg NUMERIC(8,3) NOT NULL DEFAULT 0,
    passes INTEGER,
    PRIMARY KEY (id_partida, id_jogador)
);

-- ==========================================
-- TABELA FEATURES
-- ==========================================

CREATE TABLE IF NOT EXISTS features (

    id_partida INTEGER PRIMARY KEY,
    id_mandante INTEGER,
    id_visitante INTEGER,
    rodada INTEGER,
    media_gols_mandante NUMERIC(6,3),
    media_gols_visitante NUMERIC(6,3),
    media_gols_sofridos_mandante NUMERIC(6,3),
    media_gols_sofridos_visitante NUMERIC(6,3),
    media5_gols_mandante NUMERIC(6,3),
    media5_gols_visitante NUMERIC(6,3),
    media5_gols_sofridos_mandante NUMERIC(6,3),
    media5_gols_sofridos_visitante NUMERIC(6,3),
    media_posse_mandante NUMERIC(6,3),
    media_posse_visitante NUMERIC(6,3),
    media_xg_mandante NUMERIC(6,3),
    media_xg_visitante NUMERIC(6,3),
    media_chutes_mandante NUMERIC(6,3),
    media_chutes_visitante NUMERIC(6,3),
    media_chutes_gol_mandante NUMERIC(6,3),
    media_chutes_gol_visitante NUMERIC(6,3),
    media_escanteios_mandante NUMERIC(6,3),
    media_escanteios_visitante NUMERIC(6,3),
    media_passes_mandante NUMERIC(6,3),
    media_passes_visitante NUMERIC(6,3),
    media_faltas_mandante NUMERIC(6,3),
    media_faltas_visitante NUMERIC(6,3),
    media_cartoes_amarelos_mandante NUMERIC(6,3),
    media_cartoes_amarelos_visitante NUMERIC(6,3),
    media_cartoes_vermelhos_mandante NUMERIC(6,3),
    media_cartoes_vermelhos_visitante NUMERIC(6,3),
    media_impedimentos_mandante NUMERIC(6,3),
    media_impedimentos_visitante NUMERIC(6,3),
    media_precisao_passes_mandante NUMERIC(6,3),
    media_precisao_passes_visitante NUMERIC(6,3),
    media_pontos_mandante NUMERIC(6,3),
    media_pontos_visitante NUMERIC(6,3),
    seq_sem_derrota_mandante INTEGER,
    seq_sem_derrota_visitante INTEGER,
    seq_vitorias_mandante INTEGER,
    seq_vitorias_visitante INTEGER,
    vitorias_mandante INTEGER,
    vitorias_visitante INTEGER,
    tendencia_pontos_mandante NUMERIC(6,3),
    tendencia_pontos_visitante NUMERIC(6,3),
    h2h_vitorias_mandante INTEGER,
    h2h_empates INTEGER,
    h2h_vitorias_visitante INTEGER,
    diff_ataque NUMERIC(6,3),
    diff_defesa NUMERIC(6,3),
    diff_posse NUMERIC(6,3),
    diff_xg NUMERIC(6,3),
    diff_chutes NUMERIC(6,3),
    diff_chutes_gol NUMERIC(6,3),
    diff_escanteios NUMERIC(6,3),
    diff_passes NUMERIC(6,3),
    diff_pontos NUMERIC(6,3),
    diff_faltas NUMERIC(6,3),
    diff_cartoes_amarelos NUMERIC(6,3),
    diff_cartoes_vermelhos NUMERIC(6,3),
    diff_impedimentos NUMERIC(6,3),
    diff_precisao_passes NUMERIC(6,3),
    jogos_anteriores_mandante INTEGER,
    jogos_anteriores_visitante INTEGER,
    media_forma_gols_mandante NUMERIC(6,3),
    media_forma_gols_visitante NUMERIC(6,3),
    media_forma_sofridos_mandante NUMERIC(6,3),
    media_forma_sofridos_visitante NUMERIC(6,3),
    media_forma_pontos_mandante NUMERIC(6,3),
    media_forma_pontos_visitante NUMERIC(6,3),
    media_forma_pontos_ultimos5_mandante NUMERIC(6,3),
    media_forma_pontos_ultimos5_visitante NUMERIC(6,3),
    taxa_vitorias_mandante NUMERIC(6,3),
    taxa_vitorias_visitante NUMERIC(6,3),
    dias_descanso_mandante INTEGER,
    dias_descanso_visitante INTEGER,
    CONSTRAINT fk_features_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

-- ==========================================
-- ÍNDICES
-- ==========================================

CREATE INDEX IF NOT EXISTS idx_partidas_temporada
ON partidas(temporada);
CREATE INDEX IF NOT EXISTS idx_partidas_data
ON partidas(data);
CREATE INDEX IF NOT EXISTS idx_partidas_rodada
ON partidas(rodada);
CREATE INDEX IF NOT EXISTS idx_partidas_mandante
ON partidas(id_mandante);
CREATE INDEX IF NOT EXISTS idx_partidas_visitante
ON partidas(id_visitante);
CREATE INDEX IF NOT EXISTS idx_features_partida
ON features(id_partida);
CREATE INDEX IF NOT EXISTS idx_estatisticas_partida
ON estatisticas_partida(id_partida);

-- ==========================================
-- TABELA PREVISOES
-- ==========================================

CREATE TABLE IF NOT EXISTS previsoes (

    id_previsao SERIAL PRIMARY KEY,

    id_partida INTEGER UNIQUE NOT NULL,

    data_previsao TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    prob_mandante NUMERIC(6,4),

    prob_empate NUMERIC(6,4),

    prob_visitante NUMERIC(6,4),

    classe_prevista VARCHAR(20),

    gols_mandante_previstos NUMERIC(6,2),

    gols_visitante_previstos NUMERIC(6,2),

    placar_mandante_previsto SMALLINT,

    placar_visitante_previsto SMALLINT,

    classe_prevista_gols VARCHAR(20),

    modelo VARCHAR(100) NOT NULL,

    previsao_extra_trees VARCHAR(20),
    previsao_regressao_logistica VARCHAR(20),
    previsao_xgboost VARCHAR(20),
    previsao_arvore_decisao VARCHAR(20),
    previsao_floresta_aleatoria VARCHAR(20),
    previsao_poisson VARCHAR(20),

    CONSTRAINT fk_previsao_partida
        FOREIGN KEY (id_partida)
        REFERENCES partidas(id_partida)
        ON DELETE CASCADE

);

CREATE INDEX IF NOT EXISTS idx_previsoes_partida
ON previsoes(id_partida);

CREATE TABLE IF NOT EXISTS controle_backfill_previsoes (
    temporada INTEGER PRIMARY KEY,
    status VARCHAR NOT NULL,
    previsoes_geradas INTEGER NOT NULL,
    atualizado_em TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS metricas_modelo (
    id_metrica SERIAL PRIMARY KEY,
    ambiente VARCHAR(20) NOT NULL,
    temporada INTEGER NOT NULL,
    rodada_ate INTEGER,
    partidas_avaliadas INTEGER NOT NULL,
    acertos_resultado INTEGER NOT NULL,
    assertividade_resultado NUMERIC(8,5),
    acertos_gols_ved INTEGER NOT NULL,
    assertividade_gols_ved NUMERIC(8,5),
    mae_gols_mandante NUMERIC(8,5),
    mae_gols_visitante NUMERIC(8,5),
    modelo VARCHAR(100),
    atualizado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_metricas_modelo UNIQUE (ambiente, temporada, rodada_ate)
);

CREATE INDEX IF NOT EXISTS idx_metricas_modelo_temporada
ON metricas_modelo(ambiente, temporada, rodada_ate);

CREATE OR REPLACE VIEW vw_bi_metricas_modelo AS
SELECT
    ambiente,
    temporada,
    rodada_ate,
    partidas_avaliadas,
    acertos_resultado,
    assertividade_resultado,
    acertos_gols_ved,
    assertividade_gols_ved,
    mae_gols_mandante,
    mae_gols_visitante,
    modelo,
    atualizado_em
FROM metricas_modelo;

CREATE OR REPLACE VIEW vw_bi_previsto_real AS
SELECT
    p.id_partida,
    p.temporada,
    p.rodada,
    p.data,
    mandante.nome AS mandante,
    visitante.nome AS visitante,
    pr.prob_mandante,
    pr.prob_empate,
    pr.prob_visitante,
    pr.classe_prevista,
    pr.gols_mandante_previstos,
    pr.gols_visitante_previstos,
    pr.placar_mandante_previsto,
    pr.placar_visitante_previsto,
    pr.classe_prevista_gols,
    p.gols_mandante AS gols_mandante_real,
    p.gols_visitante AS gols_visitante_real,
    CASE
        WHEN p.gols_mandante IS NULL OR p.gols_visitante IS NULL THEN NULL
        WHEN p.gols_mandante > p.gols_visitante THEN 'V'
        WHEN p.gols_mandante < p.gols_visitante THEN 'D'
        ELSE 'E'
    END AS classe_real,
    pr.modelo,
    pr.data_previsao
FROM partidas p
JOIN times mandante ON mandante.id_time = p.id_mandante
JOIN times visitante ON visitante.id_time = p.id_visitante
LEFT JOIN previsoes pr ON pr.id_partida = p.id_partida;