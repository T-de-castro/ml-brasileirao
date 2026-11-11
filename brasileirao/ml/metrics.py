"""Metrica de previsoes realizadas, separada do treinamento."""

from datetime import datetime

import pandas as pd
from sqlalchemy import text
from core.fixtures import deduplicate_fixture_records
from database.db import get_engine


class PredictionMetrics:
    def __init__(self):
        self.engine = get_engine()
        self._ensure_table()

    def _ensure_table(self):
        with self.engine.begin() as connection:
            connection.execute(text("""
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
                )
            """))

    def evaluate(self, temporada, ambiente="development", modelo=None):
        modelo = modelo or "Extra Trees"
        query = """
            SELECT p.temporada, p.rodada, p.data, p.id_partida,
                   p.id_mandante, p.id_visitante,
                   p.gols_mandante, p.gols_visitante,
                   pr.classe_prevista,
                   pr.classe_prevista_gols,
                   pr.gols_mandante_previstos,
                   pr.gols_visitante_previstos
            FROM partidas p
            JOIN previsoes pr ON pr.id_partida = p.id_partida
            WHERE p.temporada = :temporada
              AND p.gols_mandante IS NOT NULL
              AND p.gols_visitante IS NOT NULL
              AND pr.classe_prevista IS NOT NULL
              AND pr.modelo = :modelo
              AND pr.data_previsao < p.data
        """
        frame = pd.read_sql(
            text(query),
            self.engine,
            params={"temporada": temporada, "modelo": modelo},
        )
        frame = deduplicate_fixture_records(
            frame,
            season_column="temporada",
            round_column="rodada",
            home_column="id_mandante",
            away_column="id_visitante",
            date_column="data",
            match_id_column="id_partida",
            home_goals_column="gols_mandante",
            away_goals_column="gols_visitante",
        )
        if frame.empty:
            return None

        frame = frame.drop(
            columns=[
                "data",
                "id_partida",
                "id_mandante",
                "id_visitante",
            ]
        )
        frame["classe_real"] = frame.apply(
            lambda row: "V" if row.gols_mandante > row.gols_visitante
            else "D" if row.gols_mandante < row.gols_visitante else "E",
            axis=1,
        )
        frame["acerto_resultado"] = frame["classe_prevista"] == frame["classe_real"]
        frame["acerto_gols_ved"] = frame["classe_prevista_gols"] == frame["classe_real"]
        frame["erro_gols_mandante"] = (frame["gols_mandante_previstos"] - frame["gols_mandante"]).abs()
        frame["erro_gols_visitante"] = (frame["gols_visitante_previstos"] - frame["gols_visitante"]).abs()
        rodada = int(frame["rodada"].max())
        values = {
            "ambiente": ambiente,
            "temporada": int(temporada),
            "rodada_ate": rodada,
            "partidas_avaliadas": len(frame),
            "acertos_resultado": int(frame["acerto_resultado"].sum()),
            "assertividade_resultado": float(frame["acerto_resultado"].mean()),
            "acertos_gols_ved": int(frame["acerto_gols_ved"].sum()),
            "assertividade_gols_ved": float(frame["acerto_gols_ved"].mean()),
            "mae_gols_mandante": float(frame["erro_gols_mandante"].mean()),
            "mae_gols_visitante": float(frame["erro_gols_visitante"].mean()),
            "modelo": modelo,
            "atualizado_em": datetime.now(),
        }
        with self.engine.begin() as connection:
            connection.execute(text("""
                INSERT INTO metricas_modelo (
                    ambiente, temporada, rodada_ate, partidas_avaliadas,
                    acertos_resultado, assertividade_resultado,
                    acertos_gols_ved, assertividade_gols_ved,
                    mae_gols_mandante, mae_gols_visitante, modelo, atualizado_em
                ) VALUES (
                    :ambiente, :temporada, :rodada_ate, :partidas_avaliadas,
                    :acertos_resultado, :assertividade_resultado,
                    :acertos_gols_ved, :assertividade_gols_ved,
                    :mae_gols_mandante, :mae_gols_visitante, :modelo, :atualizado_em
                )
                ON CONFLICT (ambiente, temporada, rodada_ate) DO UPDATE SET
                    partidas_avaliadas = EXCLUDED.partidas_avaliadas,
                    acertos_resultado = EXCLUDED.acertos_resultado,
                    assertividade_resultado = EXCLUDED.assertividade_resultado,
                    acertos_gols_ved = EXCLUDED.acertos_gols_ved,
                    assertividade_gols_ved = EXCLUDED.assertividade_gols_ved,
                    mae_gols_mandante = EXCLUDED.mae_gols_mandante,
                    mae_gols_visitante = EXCLUDED.mae_gols_visitante,
                    modelo = EXCLUDED.modelo,
                    atualizado_em = EXCLUDED.atualizado_em
            """), values)
        return values
