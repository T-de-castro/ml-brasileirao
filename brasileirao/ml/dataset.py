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

            p.id_partida,

            p.temporada,

            p.rodada,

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

        return df

    # =====================================================
    # Treino/Teste
    # =====================================================

    def split(self, train_end_year=2024):

        df = self.load()

        treino = df[
            df["temporada"] <= train_end_year
        ].copy()

        teste = df[
            df["temporada"] > train_end_year
        ].copy()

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

            "media_posse_mandante",
            "media_posse_visitante",

            "media_xg_mandante",
            "media_xg_visitante",

            "media_chutes_mandante",
            "media_chutes_visitante",

            "media_chutes_gol_mandante",
            "media_chutes_gol_visitante",

            "media_escanteios_mandante",
            "media_escanteios_visitante",

            "media_passes_mandante",
            "media_passes_visitante",

            "media_pontos_mandante",
            "media_pontos_visitante",

            "seq_sem_derrota_mandante",
            "seq_sem_derrota_visitante",

            "tendencia_pontos_mandante",
            "tendencia_pontos_visitante",

            "diff_ataque",
            "diff_defesa",
            "diff_posse",
            "diff_xg",
            "diff_chutes",
            "diff_chutes_gol",
            "diff_escanteios",
            "diff_passes",
            "diff_pontos"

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