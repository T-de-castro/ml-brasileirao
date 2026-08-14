"""
==========================================
Sequências, Pontos e Tendências
==========================================
"""


import numpy as np


class Sequencias:

    # =====================================================
    # Resultado da partida
    # =====================================================

    @staticmethod
    def calcular_resultados(df):

        df = df.copy()

        condicoes = [

            df["gols_mandante"] > df["gols_visitante"],

            df["gols_mandante"] == df["gols_visitante"],

            df["gols_mandante"] < df["gols_visitante"]

        ]

        valores = ["V", "E", "D"]

        df["resultado_mandante"] = np.select(condicoes, valores)

        condicoes = [

            df["gols_visitante"] > df["gols_mandante"],

            df["gols_visitante"] == df["gols_mandante"],

            df["gols_visitante"] < df["gols_mandante"]

        ]

        df["resultado_visitante"] = np.select(condicoes, valores)

        return df

    # =====================================================
    # Pontos
    # =====================================================

    @staticmethod
    def calcular_pontos(df):

        df = df.copy()

        mapa = {

            "V": 3,

            "E": 1,

            "D": 0

        }

        df["pontos_mandante"] = df["resultado_mandante"].map(mapa)

        df["pontos_visitante"] = df["resultado_visitante"].map(mapa)

        return df

    # =====================================================
    # Pontos acumulados
    # =====================================================

    @staticmethod
    def calcular_pontos_acumulados(df):

        df = df.sort_values("data").copy()

        df["pontos_acumulados_mandante"] = (

            df.groupby("id_mandante")["pontos_mandante"]

            .transform(

                lambda x:

                x.shift()

                .cumsum()

            )

        )

        df["pontos_acumulados_visitante"] = (

            df.groupby("id_visitante")["pontos_visitante"]

            .transform(

                lambda x:

                x.shift()

                .cumsum()

            )

        )

        return df

    # =====================================================
    # Média de pontos
    # =====================================================

    @staticmethod
    def calcular_media_pontos(df):

        df = df.sort_values("data").copy()

        df["media_pontos_mandante"] = (

            df.groupby("id_mandante")["pontos_mandante"]

            .transform(

                lambda x:

                x.shift()

                .expanding()

                .mean()

            )

        )

        df["media_pontos_visitante"] = (

            df.groupby("id_visitante")["pontos_visitante"]

            .transform(

                lambda x:

                x.shift()

                .expanding()

                .mean()

            )

        )

        return df

    # =====================================================
    # Sequência sem derrota
    # =====================================================

    @staticmethod
    def calcular_sequencias(df):

        df = df.sort_values("data").copy()

        df["seq_sem_derrota_mandante"] = 0

        df["seq_sem_derrota_visitante"] = 0

        # -------------------------
        # Mandante
        # -------------------------

        for time in df["id_mandante"].unique():

            idx = df[df["id_mandante"] == time].index

            contador = 0

            for i in idx:

                df.loc[i, "seq_sem_derrota_mandante"] = contador

                if df.loc[i, "resultado_mandante"] == "D":

                    contador = 0

                else:

                    contador += 1

        # -------------------------
        # Visitante
        # -------------------------

        for time in df["id_visitante"].unique():

            idx = df[df["id_visitante"] == time].index

            contador = 0

            for i in idx:

                df.loc[i, "seq_sem_derrota_visitante"] = contador

                if df.loc[i, "resultado_visitante"] == "D":

                    contador = 0

                else:

                    contador += 1

        return df

    # =====================================================
    # Tendência recente
    # =====================================================

    @staticmethod
    def calcular_tendencias(df):

        df = df.sort_values("data").copy()

        df["tendencia_pontos_mandante"] = (

            df.groupby("id_mandante")["pontos_mandante"]

            .transform(

                lambda x:

                x.shift()

                .rolling(5, min_periods=1)

                .mean()

            )

        )

        df["tendencia_pontos_visitante"] = (

            df.groupby("id_visitante")["pontos_visitante"]

            .transform(

                lambda x:

                x.shift()

                .rolling(5, min_periods=1)

                .mean()

            )

        )

        return df