"""Gera previsoes ausentes da temporada em ordem cronologica por rodada."""

import pandas as pd
from sqlalchemy import text

from database.db import get_engine
from etl.features import FeaturesGenerator
from ml.predict import MODEL_PREDICTION_COLUMNS, Predictor
from ml.train import train_models
from ml.metrics import PredictionMetrics


def backfill_season_predictions(temporada):
    engine = get_engine()
    rodadas = pd.read_sql(
        text("""
            SELECT DISTINCT rodada
            FROM partidas
            WHERE temporada = :temporada
              AND rodada IS NOT NULL
              AND (
                    (gols_mandante IS NOT NULL AND gols_visitante IS NOT NULL)
                    OR data <= CURRENT_TIMESTAMP
              )
            ORDER BY rodada
        """),
        engine,
        params={"temporada": temporada},
    )
    if rodadas.empty:
        return 0

    generator = FeaturesGenerator()

    for rodada in rodadas["rodada"]:
        rodada = int(rodada)
        partidas_ausentes = pd.read_sql(
            text("""
                SELECT p.id_partida
                FROM partidas p
                LEFT JOIN previsoes pr ON pr.id_partida = p.id_partida
                WHERE p.temporada = :temporada
                  AND p.rodada = :rodada
                    AND (
                        pr.id_partida IS NULL
                        OR pr.previsao_extra_trees IS NULL
                        OR pr.previsao_regressao_logistica IS NULL
                        OR pr.previsao_xgboost IS NULL
                        OR pr.previsao_arvore_decisao IS NULL
                        OR pr.previsao_floresta_aleatoria IS NULL
                        OR pr.previsao_poisson IS NULL
                    )
            """),
            engine,
            params={"temporada": temporada, "rodada": rodada},
        )
        if partidas_ausentes.empty:
            continue

        train_models(train_before_round=rodada, fast_backfill=True)
        features = generator.generate(
            as_of_season=temporada,
            before_round=rodada,
        )
        features = features[
            features["id_partida"].isin(partidas_ausentes["id_partida"])
        ]
        Predictor().predict(
            matches=features,
            model_columns_only=True,
        )

    return None


def atualizar_previsoes_futuras(temporada):
    train_models(auto_select=False)
    predictor = Predictor()
    predictor.predict(include_completed=False, temporada=temporada)
    metrica = PredictionMetrics().evaluate(
        temporada,
        "production",
        predictor.model_name,
    )
    return metrica


def executar_backfill_historico_unico(temporada):
    engine = get_engine()
    with engine.begin() as connection:
        for column in MODEL_PREDICTION_COLUMNS.values():
            connection.execute(text(
                f'ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS "{column}" VARCHAR(20)'
            ))
    pendentes = engine.connect().execute(text("""
        SELECT COUNT(*)
        FROM partidas p
        LEFT JOIN previsoes pr ON p.id_partida = pr.id_partida
                WHERE p.temporada = :temporada
                    AND (
                                (p.gols_mandante IS NOT NULL AND p.gols_visitante IS NOT NULL)
                                OR p.data <= CURRENT_TIMESTAMP
                    )
          AND (
                pr.id_partida IS NULL
                OR pr.previsao_extra_trees IS NULL
                OR pr.previsao_regressao_logistica IS NULL
                OR pr.previsao_xgboost IS NULL
                OR pr.previsao_arvore_decisao IS NULL
                OR pr.previsao_floresta_aleatoria IS NULL
                OR pr.previsao_poisson IS NULL
          )
    """), {"temporada": temporada}).scalar_one()
    if not pendentes:
        return {
            "status": "concluido",
            "previsoes_geradas": 0,
            "executou_agora": False,
        }

    antes = engine.connect().execute(text("""
           SELECT COUNT(*) FILTER (WHERE pr.previsao_extra_trees IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_arvore_decisao IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_floresta_aleatoria IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_regressao_logistica IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_poisson IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_xgboost IS NOT NULL)
        FROM partidas p
        LEFT JOIN previsoes pr ON p.id_partida = pr.id_partida
        WHERE p.temporada = :temporada
    """), {"temporada": temporada}).scalar_one()
    backfill_season_predictions(temporada)
    train_models()
    Predictor().predict(
        include_completed=False,
        model_columns_only=True,
        overwrite_model_columns=True,
    )
    depois = engine.connect().execute(text("""
           SELECT COUNT(*) FILTER (WHERE pr.previsao_extra_trees IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_arvore_decisao IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_floresta_aleatoria IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_regressao_logistica IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_poisson IS NOT NULL)
               + COUNT(*) FILTER (WHERE pr.previsao_xgboost IS NOT NULL)
        FROM partidas p
        LEFT JOIN previsoes pr ON p.id_partida = pr.id_partida
        WHERE p.temporada = :temporada
    """), {"temporada": temporada}).scalar_one()
    novas = depois - antes
    return {
        "status": "concluido",
        "previsoes_geradas": novas,
        "executou_agora": True,
    }