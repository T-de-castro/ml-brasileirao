CREATE EXTENSION IF NOT EXISTS dblink;

ALTER TABLE fato_previsao
    ADD COLUMN IF NOT EXISTS gols_mandante_previstos NUMERIC(6, 2),
    ADD COLUMN IF NOT EXISTS gols_visitante_previstos NUMERIC(6, 2),
    ADD COLUMN IF NOT EXISTS placar_mandante_previsto SMALLINT,
    ADD COLUMN IF NOT EXISTS placar_visitante_previsto SMALLINT,
    ADD COLUMN IF NOT EXISTS previsao_gols_resultado CHAR(1),
    ADD COLUMN IF NOT EXISTS previsao_extra_trees VARCHAR(20),
    ADD COLUMN IF NOT EXISTS previsao_regressao_logistica VARCHAR(20),
    ADD COLUMN IF NOT EXISTS previsao_xgboost VARCHAR(20),
    ADD COLUMN IF NOT EXISTS previsao_arvore_decisao VARCHAR(20),
    ADD COLUMN IF NOT EXISTS previsao_floresta_aleatoria VARCHAR(20),
    ADD COLUMN IF NOT EXISTS previsao_poisson VARCHAR(20);

CREATE TABLE IF NOT EXISTS fato_estatisticas_partida (
    id_partida INTEGER PRIMARY KEY,
    posse_mandante NUMERIC(6,2), posse_visitante NUMERIC(6,2),
    chutes_mandante INTEGER, chutes_visitante INTEGER,
    chutes_gol_mandante INTEGER, chutes_gol_visitante INTEGER,
    passes_mandante INTEGER, passes_visitante INTEGER,
    passes_certos_mandante INTEGER, passes_certos_visitante INTEGER,
    precisao_passes_mandante NUMERIC(6,2), precisao_passes_visitante NUMERIC(6,2),
    escanteios_mandante INTEGER, escanteios_visitante INTEGER,
    xg_mandante NUMERIC(8,3), xg_visitante NUMERIC(8,3),
    chutes_dentro_area_mandante INTEGER, chutes_dentro_area_visitante INTEGER,
    chutes_fora_area_mandante INTEGER, chutes_fora_area_visitante INTEGER,
    grandes_chances_mandante INTEGER, grandes_chances_visitante INTEGER,
    grandes_chances_marcadas_mandante INTEGER, grandes_chances_marcadas_visitante INTEGER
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
        FOREIGN KEY (id_partida) REFERENCES fato_partidas(id_partida) ON DELETE CASCADE
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_time_partida_partida_tipo
    ON time_partida (id_partida, tipo);
CREATE UNIQUE INDEX IF NOT EXISTS uq_time_partida_partida_time
    ON time_partida (id_partida, id_time);
CREATE INDEX IF NOT EXISTS idx_time_partida_time
    ON time_partida (id_time);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'chk_time_partida_tipo'
          AND conrelid = 'time_partida'::regclass
    ) THEN
        ALTER TABLE time_partida
            ADD CONSTRAINT chk_time_partida_tipo
            CHECK (tipo IN ('mandante', 'visitante'));
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_time_partida_time'
          AND conrelid = 'time_partida'::regclass
    ) THEN
        ALTER TABLE time_partida
            ADD CONSTRAINT fk_time_partida_time
            FOREIGN KEY (id_time) REFERENCES d_times(id_time);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'fk_time_partida_partida'
          AND conrelid = 'time_partida'::regclass
    ) THEN
        ALTER TABLE time_partida
            ADD CONSTRAINT fk_time_partida_partida
            FOREIGN KEY (id_partida) REFERENCES fato_partidas(id_partida) ON DELETE CASCADE;
    END IF;
END;
$$;

DROP PROCEDURE IF EXISTS sp_atualizar_dw();

CREATE OR REPLACE PROCEDURE sp_atualizar_dw(source_connection TEXT)
LANGUAGE plpgsql
AS $$
DECLARE
    carga_id BIGINT;
    inicio_carga TIMESTAMP := clock_timestamp();
BEGIN
    INSERT INTO log_carga_dw (inicio, status, mensagem)
    VALUES (inicio_carga, 'executando', 'Carga iniciada')
    RETURNING id_carga INTO carga_id;

    UPDATE d_times destino
    SET nome = origem.nome,
        sigla = COALESCE(NULLIF(origem.sigla, ''), destino.sigla),
        id_time_origem = origem.id_time
    FROM dblink(
        source_connection,
        'SELECT id_time, nome, sigla FROM times'
    ) AS origem(id_time INTEGER, nome VARCHAR(100), sigla VARCHAR(10))
    WHERE destino.id_time_origem = origem.id_time
       OR (destino.id_time_origem IS NULL AND lower(destino.nome) = lower(origem.nome));

    LOCK TABLE d_times IN SHARE ROW EXCLUSIVE MODE;

    WITH origem AS (
        SELECT *
        FROM dblink(
            source_connection,
            'SELECT id_time, nome, sigla FROM times'
        ) AS t(id_time INTEGER, nome VARCHAR(100), sigla VARCHAR(10))
    ), novos AS (
        SELECT origem.*,
               COALESCE((SELECT MAX(id_time) FROM d_times), 0)
                   + ROW_NUMBER() OVER (ORDER BY origem.id_time) AS novo_id
        FROM origem
        LEFT JOIN d_times destino
            ON destino.id_time_origem = origem.id_time
        WHERE destino.id_time IS NULL
    )
    INSERT INTO d_times (id_time, nome, sigla, id_time_origem)
    SELECT novo_id,
           nome,
           COALESCE(NULLIF(sigla, ''), 'T' || id_time::TEXT),
           id_time
    FROM novos
    ON CONFLICT (id_time) DO UPDATE
    SET nome = EXCLUDED.nome,
        sigla = EXCLUDED.sigla,
        id_time_origem = EXCLUDED.id_time_origem;

    INSERT INTO d_calendario (
        id_data, data, dia, mes, nome_mes, ano, trimestre, dia_semana
    )
    SELECT DISTINCT
           TO_CHAR(origem.data, 'YYYYMMDD')::INTEGER,
           origem.data,
           EXTRACT(DAY FROM origem.data)::INTEGER,
           EXTRACT(MONTH FROM origem.data)::INTEGER,
           TO_CHAR(origem.data, 'TMMonth'),
           EXTRACT(YEAR FROM origem.data)::INTEGER,
           EXTRACT(QUARTER FROM origem.data)::INTEGER,
           TO_CHAR(origem.data, 'TMDay')
    FROM dblink(
        source_connection,
        'SELECT DISTINCT data::date FROM partidas'
    ) AS origem(data DATE)
    ON CONFLICT (id_data) DO UPDATE
    SET data = EXCLUDED.data,
        dia = EXCLUDED.dia,
        mes = EXCLUDED.mes,
        nome_mes = EXCLUDED.nome_mes,
        ano = EXCLUDED.ano,
        trimestre = EXCLUDED.trimestre,
        dia_semana = EXCLUDED.dia_semana;

    WITH origem AS (
        SELECT *
        FROM dblink(
            source_connection,
            'SELECT id_partida, temporada, rodada, data::date, id_mandante, id_visitante, gols_mandante, gols_visitante FROM partidas'
        ) AS p(
            id_partida INTEGER,
            temporada INTEGER,
            rodada INTEGER,
            data DATE,
            id_mandante INTEGER,
            id_visitante INTEGER,
            gols_mandante INTEGER,
            gols_visitante INTEGER
        )
    )
    INSERT INTO fato_partidas (
        id_partida, temporada, rodada, id_clube_mandante,
        id_clube_visitante, gols_mandante, gols_visitante,
        status, resultado, id_data
    )
    SELECT origem.id_partida,
           origem.temporada,
           origem.rodada,
           mandante.id_time,
           visitante.id_time,
           COALESCE(origem.gols_mandante, 0),
           COALESCE(origem.gols_visitante, 0),
           CASE
               WHEN origem.gols_mandante IS NOT NULL
                AND origem.gols_visitante IS NOT NULL THEN 'concluida'
               ELSE 'agendada'
           END,
           CASE
               WHEN origem.gols_mandante IS NULL
                 OR origem.gols_visitante IS NULL THEN NULL
               WHEN origem.gols_mandante > origem.gols_visitante THEN 'V'
               WHEN origem.gols_mandante < origem.gols_visitante THEN 'D'
               ELSE 'E'
           END,
           TO_CHAR(origem.data, 'YYYYMMDD')::INTEGER
    FROM origem
    JOIN d_times mandante ON mandante.id_time_origem = origem.id_mandante
    JOIN d_times visitante ON visitante.id_time_origem = origem.id_visitante
    ON CONFLICT (id_partida) DO UPDATE
    SET temporada = EXCLUDED.temporada,
        rodada = EXCLUDED.rodada,
        id_clube_mandante = EXCLUDED.id_clube_mandante,
        id_clube_visitante = EXCLUDED.id_clube_visitante,
        gols_mandante = EXCLUDED.gols_mandante,
        gols_visitante = EXCLUDED.gols_visitante,
        status = EXCLUDED.status,
        resultado = EXCLUDED.resultado,
        id_data = EXCLUDED.id_data;

    INSERT INTO time_partida (id_time, tipo, id_partida)
    SELECT id_clube_mandante, 'mandante', id_partida
    FROM fato_partidas
    UNION ALL
    SELECT id_clube_visitante, 'visitante', id_partida
    FROM fato_partidas
    ON CONFLICT (id_partida, tipo) DO UPDATE
    SET id_time = EXCLUDED.id_time;

    INSERT INTO fato_estatisticas_partida (
        id_partida, posse_mandante, posse_visitante,
        chutes_mandante, chutes_visitante, chutes_gol_mandante,
        chutes_gol_visitante, passes_mandante, passes_visitante,
        passes_certos_mandante, passes_certos_visitante,
        precisao_passes_mandante, precisao_passes_visitante,
        escanteios_mandante, escanteios_visitante, xg_mandante, xg_visitante,
        chutes_dentro_area_mandante, chutes_dentro_area_visitante,
        chutes_fora_area_mandante, chutes_fora_area_visitante,
        grandes_chances_mandante, grandes_chances_visitante,
        grandes_chances_marcadas_mandante, grandes_chances_marcadas_visitante
    )
    SELECT *
    FROM dblink(
        source_connection,
        'SELECT id_partida, posse_mandante, posse_visitante, chutes_mandante, chutes_visitante, chutes_gol_mandante, chutes_gol_visitante, passes_mandante, passes_visitante, passes_certos_mandante, passes_certos_visitante, precisao_passes_api_mandante, precisao_passes_api_visitante, escanteios_mandante, escanteios_visitante, xg_mandante, xg_visitante, chutes_dentro_area_mandante, chutes_dentro_area_visitante, chutes_fora_area_mandante, chutes_fora_area_visitante, grandes_chances_mandante, grandes_chances_visitante, grandes_chances_marcadas_mandante, grandes_chances_marcadas_visitante FROM estatisticas_partida'
    ) AS e(
        id_partida INTEGER, posse_mandante NUMERIC, posse_visitante NUMERIC,
        chutes_mandante NUMERIC, chutes_visitante NUMERIC, chutes_gol_mandante NUMERIC,
        chutes_gol_visitante NUMERIC, passes_mandante NUMERIC, passes_visitante NUMERIC,
        passes_certos_mandante NUMERIC, passes_certos_visitante NUMERIC,
        precisao_passes_mandante NUMERIC, precisao_passes_visitante NUMERIC,
        escanteios_mandante NUMERIC, escanteios_visitante NUMERIC,
        xg_mandante NUMERIC, xg_visitante NUMERIC,
        chutes_dentro_area_mandante NUMERIC, chutes_dentro_area_visitante NUMERIC,
        chutes_fora_area_mandante NUMERIC, chutes_fora_area_visitante NUMERIC,
        grandes_chances_mandante NUMERIC, grandes_chances_visitante NUMERIC,
        grandes_chances_marcadas_mandante NUMERIC, grandes_chances_marcadas_visitante NUMERIC
    )
    ON CONFLICT (id_partida) DO UPDATE SET
        posse_mandante = EXCLUDED.posse_mandante,
        posse_visitante = EXCLUDED.posse_visitante,
        chutes_mandante = EXCLUDED.chutes_mandante,
        chutes_visitante = EXCLUDED.chutes_visitante,
        chutes_gol_mandante = EXCLUDED.chutes_gol_mandante,
        chutes_gol_visitante = EXCLUDED.chutes_gol_visitante,
        passes_mandante = EXCLUDED.passes_mandante,
        passes_visitante = EXCLUDED.passes_visitante,
        passes_certos_mandante = EXCLUDED.passes_certos_mandante,
        passes_certos_visitante = EXCLUDED.passes_certos_visitante,
        precisao_passes_mandante = EXCLUDED.precisao_passes_mandante,
        precisao_passes_visitante = EXCLUDED.precisao_passes_visitante,
        escanteios_mandante = EXCLUDED.escanteios_mandante,
        escanteios_visitante = EXCLUDED.escanteios_visitante,
        xg_mandante = EXCLUDED.xg_mandante,
        xg_visitante = EXCLUDED.xg_visitante,
        chutes_dentro_area_mandante = EXCLUDED.chutes_dentro_area_mandante,
        chutes_dentro_area_visitante = EXCLUDED.chutes_dentro_area_visitante,
        chutes_fora_area_mandante = EXCLUDED.chutes_fora_area_mandante,
        chutes_fora_area_visitante = EXCLUDED.chutes_fora_area_visitante,
        grandes_chances_mandante = EXCLUDED.grandes_chances_mandante,
        grandes_chances_visitante = EXCLUDED.grandes_chances_visitante,
        grandes_chances_marcadas_mandante = EXCLUDED.grandes_chances_marcadas_mandante,
        grandes_chances_marcadas_visitante = EXCLUDED.grandes_chances_marcadas_visitante;

    INSERT INTO fato_estatisticas_jogador
    SELECT *
    FROM dblink(
        source_connection,
        'SELECT id_partida, temporada, id_jogador, nome_jogador, id_time, nome_time, jogou, gols, chutes, chutes_no_alvo, xg, passes FROM estatisticas_jogador'
    ) AS j(
        id_partida INTEGER, temporada INTEGER, id_jogador INTEGER,
        nome_jogador VARCHAR(150), id_time INTEGER, nome_time VARCHAR(100),
        jogou BOOLEAN, gols INTEGER, chutes INTEGER, chutes_no_alvo INTEGER,
        xg NUMERIC, passes INTEGER
    )
    ON CONFLICT (id_partida, id_jogador) DO UPDATE SET
        temporada = EXCLUDED.temporada,
        nome_jogador = EXCLUDED.nome_jogador,
        id_time = EXCLUDED.id_time,
        nome_time = EXCLUDED.nome_time,
        jogou = EXCLUDED.jogou,
        gols = EXCLUDED.gols,
        chutes = EXCLUDED.chutes,
        chutes_no_alvo = EXCLUDED.chutes_no_alvo,
        xg = EXCLUDED.xg,
        passes = EXCLUDED.passes;

    WITH origem AS (
        SELECT *
        FROM dblink(
            source_connection,
            'SELECT pr.id_previsao, pr.id_partida, pr.prob_mandante, pr.prob_empate, pr.prob_visitante, pr.modelo, pr.classe_prevista, pr.data_previsao, p.gols_mandante, p.gols_visitante, pr.gols_mandante_previstos, pr.gols_visitante_previstos, pr.placar_mandante_previsto, pr.placar_visitante_previsto, pr.classe_prevista_gols FROM previsoes pr JOIN partidas p ON p.id_partida = pr.id_partida WHERE pr.classe_prevista IS NOT NULL'
        ) AS p(
            id_previsao INTEGER,
            id_partida INTEGER,
            prob_mandante NUMERIC,
            prob_empate NUMERIC,
            prob_visitante NUMERIC,
            modelo VARCHAR(100),
            classe_prevista VARCHAR(20),
            data_previsao TIMESTAMP,
            gols_mandante INTEGER,
            gols_visitante INTEGER,
            gols_mandante_previstos NUMERIC,
            gols_visitante_previstos NUMERIC,
            placar_mandante_previsto SMALLINT,
            placar_visitante_previsto SMALLINT,
            classe_prevista_gols VARCHAR(20)
        )
    )
    INSERT INTO fato_previsao (
        id_previsao, id_partida, prob_vitoria_mandante,
        prob_empate, prob_vitoria_visitante, modelo,
        previsao_resultado, resultado_real, data_previsao,
        gols_mandante_previstos, gols_visitante_previstos,
        placar_mandante_previsto, placar_visitante_previsto,
        previsao_gols_resultado
    )
    SELECT id_previsao,
           id_partida,
           ROUND(COALESCE(prob_mandante, 0) * 100, 2),
           ROUND(COALESCE(prob_empate, 0) * 100, 2),
           ROUND(COALESCE(prob_visitante, 0) * 100, 2),
           modelo,
           LEFT(classe_prevista, 1),
           CASE
               WHEN gols_mandante IS NULL OR gols_visitante IS NULL THEN NULL
               WHEN gols_mandante > gols_visitante THEN 'V'
               WHEN gols_mandante < gols_visitante THEN 'D'
               ELSE 'E'
           END,
           COALESCE(data_previsao, CURRENT_TIMESTAMP),
           gols_mandante_previstos,
           gols_visitante_previstos,
           placar_mandante_previsto,
           placar_visitante_previsto,
           LEFT(classe_prevista_gols, 1)
    FROM origem
    ON CONFLICT (id_previsao) DO UPDATE
    SET id_partida = EXCLUDED.id_partida,
        prob_vitoria_mandante = EXCLUDED.prob_vitoria_mandante,
        prob_empate = EXCLUDED.prob_empate,
        prob_vitoria_visitante = EXCLUDED.prob_vitoria_visitante,
        modelo = EXCLUDED.modelo,
        previsao_resultado = EXCLUDED.previsao_resultado,
        resultado_real = EXCLUDED.resultado_real,
        data_previsao = EXCLUDED.data_previsao,
        gols_mandante_previstos = EXCLUDED.gols_mandante_previstos,
        gols_visitante_previstos = EXCLUDED.gols_visitante_previstos,
        placar_mandante_previsto = EXCLUDED.placar_mandante_previsto,
        placar_visitante_previsto = EXCLUDED.placar_visitante_previsto,
        previsao_gols_resultado = EXCLUDED.previsao_gols_resultado;

    UPDATE log_carga_dw
    SET fim = clock_timestamp(),
        status = 'sucesso',
        registros_partidas = (SELECT COUNT(*) FROM fato_partidas),
        registros_previsoes = (SELECT COUNT(*) FROM fato_previsao),
        mensagem = 'Carga concluida com sucesso'
    WHERE id_carga = carga_id;

EXCEPTION WHEN OTHERS THEN
    UPDATE log_carga_dw
    SET fim = clock_timestamp(),
        status = 'erro',
        mensagem = SQLERRM
    WHERE id_carga = carga_id;
    RAISE;
END;
$$;
