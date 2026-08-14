"""
==========================================
Cálculo das Médias
==========================================
"""

import pandas as pd


class Medias:

    # =====================================================
    # Média de gols marcados e sofridos
    # =====================================================

    @staticmethod
    def calcular_media_gols(df):

        df = df.sort_values("data").copy()

        # -----------------------------
        # Mandante
        # -----------------------------

        df["media_gols_mandante"] = (

            df.groupby("id_mandante")["gols_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_gols_sofridos_mandante"] = (

            df.groupby("id_mandante")["gols_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        # -----------------------------
        # Visitante
        # -----------------------------

        df["media_gols_visitante"] = (

            df.groupby("id_visitante")["gols_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_gols_sofridos_visitante"] = (

            df.groupby("id_visitante")["gols_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média dos últimos 5 jogos
    # =====================================================

    @staticmethod
    def calcular_media5(df):

        df = df.sort_values("data").copy()

        df["media5_gols_mandante"] = (

            df.groupby("id_mandante")["gols_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .rolling(5, min_periods=1)

                 .mean()

            )

        )

        df["media5_gols_visitante"] = (

            df.groupby("id_visitante")["gols_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .rolling(5, min_periods=1)

                 .mean()

            )

        )

        df["media5_gols_sofridos_mandante"] = (

            df.groupby("id_mandante")["gols_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .rolling(5, min_periods=1)

                 .mean()

            )

        )

        df["media5_gols_sofridos_visitante"] = (

            df.groupby("id_visitante")["gols_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .rolling(5, min_periods=1)

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média de Posse
    # =====================================================

    @staticmethod
    def calcular_media_posse(df):

        df = df.sort_values("data").copy()

        df["media_posse_mandante"] = (

            df.groupby("id_mandante")["posse_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_posse_visitante"] = (

            df.groupby("id_visitante")["posse_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média xG
    # =====================================================

    @staticmethod
    def calcular_media_xg(df):

        df = df.sort_values("data").copy()

        df["media_xg_mandante"] = (

            df.groupby("id_mandante")["xg_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_xg_visitante"] = (

            df.groupby("id_visitante")["xg_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média Chutes
    # =====================================================

    @staticmethod
    def calcular_media_chutes(df):

        df = df.sort_values("data").copy()

        df["media_chutes_mandante"] = (

            df.groupby("id_mandante")["chutes_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_chutes_visitante"] = (

            df.groupby("id_visitante")["chutes_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_chutes_gol_mandante"] = (

            df.groupby("id_mandante")["chutes_gol_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_chutes_gol_visitante"] = (

            df.groupby("id_visitante")["chutes_gol_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média Escanteios
    # =====================================================

    @staticmethod
    def calcular_media_escanteios(df):

        df = df.sort_values("data").copy()

        df["media_escanteios_mandante"] = (

            df.groupby("id_mandante")["escanteios_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_escanteios_visitante"] = (

            df.groupby("id_visitante")["escanteios_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df

    # =====================================================
    # Média Passes
    # =====================================================

    @staticmethod
    def calcular_media_passes(df):

        df = df.sort_values("data").copy()

        df["media_passes_mandante"] = (

            df.groupby("id_mandante")["passes_mandante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        df["media_passes_visitante"] = (

            df.groupby("id_visitante")["passes_visitante"]

            .transform(

                lambda x:

                x.shift()

                 .expanding()

                 .mean()

            )

        )

        return df