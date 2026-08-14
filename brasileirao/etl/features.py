"""
==========================================
Geração das Features para Machine Learning
==========================================
"""

import pandas as pd

from database.db import get_engine

from etl.medias import Medias
from etl.sequencias import Sequencias


class FeaturesGenerator:

    def __init__(self):

        self.engine = get_engine()

    # =====================================================
    # Carregar dados
    # =====================================================

    def load_data(self):

        query = """
            SELECT

                p.*,

                e.posse_mandante,
                e.posse_visitante,

                e.chutes_mandante,
                e.chutes_visitante,

                e.chutes_gol_mandante,
                e.chutes_gol_visitante,

                e.escanteios_mandante,
                e.escanteios_visitante,

                e.passes_mandante,
                e.passes_visitante,

                e.xg_mandante,
                e.xg_visitante

            FROM partidas p

            LEFT JOIN estatisticas_partida e

                ON p.id_partida = e.id_partida

            ORDER BY data
        """

        return pd.read_sql(query, self.engine)

    # =====================================================
    # Diferenças
    # =====================================================

    @staticmethod
    def calcular_diferencas(df):

        df["diff_ataque"] = (
            df["media_gols_mandante"]
            - df["media_gols_visitante"]
        )

        df["diff_defesa"] = (
            df["media_gols_sofridos_visitante"]
            - df["media_gols_sofridos_mandante"]
        )

        df["diff_posse"] = (
            df["media_posse_mandante"]
            - df["media_posse_visitante"]
        )

        df["diff_xg"] = (
            df["media_xg_mandante"]
            - df["media_xg_visitante"]
        )

        df["diff_chutes"] = (
            df["media_chutes_mandante"]
            - df["media_chutes_visitante"]
        )

        df["diff_chutes_gol"] = (
            df["media_chutes_gol_mandante"]
            - df["media_chutes_gol_visitante"]
        )

        df["diff_escanteios"] = (
            df["media_escanteios_mandante"]
            - df["media_escanteios_visitante"]
        )

        df["diff_passes"] = (
            df["media_passes_mandante"]
            - df["media_passes_visitante"]
        )

        df["diff_pontos"] = (
            df["media_pontos_mandante"]
            - df["media_pontos_visitante"]
        )

        return df

    # =====================================================
    # Gerar Features
    # =====================================================

    def generate(self):

        print("Carregando partidas...")

        df = self.load_data()

        print("Calculando resultados...")

        df = Sequencias.calcular_resultados(df)

        print("Calculando pontos...")

        df = Sequencias.calcular_pontos(df)

        print("Calculando médias...")

        df = Medias.calcular_media_gols(df)
        df = Medias.calcular_media5(df)
        df = Medias.calcular_media_posse(df)
        df = Medias.calcular_media_xg(df)
        df = Medias.calcular_media_chutes(df)
        df = Medias.calcular_media_escanteios(df)
        df = Medias.calcular_media_passes(df)

        print("Calculando sequências...")

        df = Sequencias.calcular_pontos_acumulados(df)
        df = Sequencias.calcular_media_pontos(df)
        df = Sequencias.calcular_sequencias(df)
        df = Sequencias.calcular_tendencias(df)

        print("Calculando diferenças...")

        df = self.calcular_diferencas(df)

        return df

    # =====================================================
    # Salvar Features
    # =====================================================

    def save(self, df):

        colunas = [

            "id_partida",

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

        df[colunas].to_sql(

            "features",

            self.engine,

            if_exists="replace",

            index=False

        )

        print("Tabela FEATURES atualizada.")