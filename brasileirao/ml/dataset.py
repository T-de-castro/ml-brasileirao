"""
==========================================
Dataset para Machine Learning
==========================================
"""

import pandas as pd

from database.db import get_engine


class Dataset:

    def __init__(self):

        self.engine = get_engine()

    # =====================================================
    # Carregar dataset
    # =====================================================

    def load(self):

        query = """
        SELECT

            p.temporada,

            p.data,

            p.gols_mandante,

            p.gols_visitante,

            CASE

                WHEN p.gols_mandante > p.gols_visitante THEN 'V'

                WHEN p.gols_mandante = p.gols_visitante THEN 'E'

                ELSE 'D'

            END AS resultado,

            f.*

        FROM partidas p

        INNER JOIN features f

            ON p.id_partida = f.id_partida

        ORDER BY p.data
        """

        df = pd.read_sql(query, self.engine)
        df = df.loc[:, ~df.columns.duplicated()].copy()
        df["data"] = pd.to_datetime(df["data"], errors="coerce")
        df = df.sort_values(["data", "id_partida"]).reset_index(drop=True)

        return df

    # =====================================================
    # Treino/Teste
    # =====================================================

    def split(self, train_end_year=2024):

        df = self.load().copy()

        df = df[df["rodada"] > 2].copy()

        if df.empty:
            raise ValueError("Dataset vazio para treino/teste.")

        temporadas = (
            df.groupby("temporada")["data"]
            .max()
            .sort_values()
            .index
            .tolist()
        )

        if len(temporadas) > 1:
            temporada_teste = temporadas[-1]
            treino = df[df["temporada"] != temporada_teste].copy()
            teste = df[df["temporada"] == temporada_teste].copy()
            return treino, teste

        if len(df) >= 3:
            corte = max(1, int(len(df) * 0.8))
            treino = df.iloc[:corte].copy()
            teste = df.iloc[corte:].copy()

        elif len(df) == 2:
            treino = df.iloc[[0]].copy()
            teste = df.iloc[[1]].copy()

        else:
            treino = df.iloc[[0]].copy()
            teste = df.iloc[[0]].copy()

        return treino, teste

    # =====================================================
    # Features
    # =====================================================

    @staticmethod
    def get_features():

        return [

            "media_gols_mandante",
            "media_gols_visitante",

            "media_gols_sofridos_mandante",
            "media_gols_sofridos_visitante",

            "media5_gols_mandante",
            "media5_gols_visitante",

            "media5_gols_sofridos_mandante",
            "media5_gols_sofridos_visitante",

            "media_pontos_mandante",
            "media_pontos_visitante",

            "id_mandante",
            "id_visitante",
            "rodada",

            "seq_sem_derrota_mandante",
            "seq_sem_derrota_visitante",

            "seq_vitorias_mandante",
            "seq_vitorias_visitante",

            "vitorias_mandante",
            "vitorias_visitante",

            "tendencia_pontos_mandante",
            "tendencia_pontos_visitante",

            "h2h_vitorias_mandante",
            "h2h_empates",
            "h2h_vitorias_visitante",

            "diff_ataque",
            "diff_defesa",
            "diff_pontos",

            "jogos_anteriores_mandante",
            "jogos_anteriores_visitante",
            "media_forma_gols_mandante",
            "media_forma_gols_visitante",
            "media_forma_sofridos_mandante",
            "media_forma_sofridos_visitante",
            "media_forma_pontos_mandante",
            "media_forma_pontos_visitante",
            "media_forma_pontos_ultimos5_mandante",
            "media_forma_pontos_ultimos5_visitante",
            "taxa_vitorias_mandante",
            "taxa_vitorias_visitante",
            "dias_descanso_mandante",
            "dias_descanso_visitante"

        ]

    # =====================================================
    # Variável alvo
    # =====================================================

    @staticmethod
    def get_target(df):

        return df["resultado"].map({

            "V": 2,

            "E": 1,

            "D": 0

        })