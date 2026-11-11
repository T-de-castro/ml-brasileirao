"""
==========================================
Sequências, Pontos e Tendências
==========================================
"""


import numpy as np
import pandas as pd


class Sequencias:

    @staticmethod
    def calcular_resultados(df):

        df = df.copy()

        for coluna in ["gols_mandante", "gols_visitante"]:
            df[coluna] = pd.to_numeric(df[coluna], errors="coerce")

        concluida = (
            df["gols_mandante"].notna()
            & df["gols_visitante"].notna()
        )

        condicoes_mandante = [
            df["gols_mandante"] > df["gols_visitante"],
            df["gols_mandante"] == df["gols_visitante"],
            df["gols_mandante"] < df["gols_visitante"]
        ]

        valores_mandante = [
            "V",  # Vitória do mandante
            "E",  # Empate
            "D"   # Vitória do visitante
        ]

        condicoes_visitante = [
            df["gols_visitante"] > df["gols_mandante"],
            df["gols_visitante"] == df["gols_mandante"],
            df["gols_visitante"] < df["gols_mandante"]
        ]

        valores_visitante = [
            "V",  # Vitória do visitante
            "E",  # Empate
            "D"   # Vitória do mandante
        ]

        df["resultado_mandante"] = np.select(
            condicoes_mandante,
            valores_mandante,
            default=None
        )

        df["resultado_visitante"] = np.select(
            condicoes_visitante,
            valores_visitante,
            default=None
        )

        df.loc[~concluida, ["resultado_mandante", "resultado_visitante"]] = None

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

    @staticmethod
    def calcular_vitorias(df):

        df = df.sort_values(["data", "id_partida"]).copy()

        df["vitorias_mandante"] = (
            df.groupby("id_mandante")["resultado_mandante"]
            .transform(lambda x: (x.shift() == "V").cumsum())
        )

        df["vitorias_visitante"] = (
            df.groupby("id_visitante")["resultado_visitante"]
            .transform(lambda x: (x.shift() == "V").cumsum())
        )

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

        df["seq_vitorias_mandante"] = 0

        df["seq_vitorias_visitante"] = 0

        # -------------------------
        # Mandante
        # -------------------------

        for time in df["id_mandante"].unique():

            idx = df[df["id_mandante"] == time].index

            contador = 0

            contador_vitorias = 0

            for i in idx:

                df.loc[i, "seq_sem_derrota_mandante"] = contador

                df.loc[i, "seq_vitorias_mandante"] = contador_vitorias

                resultado = df.loc[i, "resultado_mandante"]
                if resultado not in {"V", "E", "D"}:
                    continue

                if resultado == "D":

                    contador = 0

                else:

                    contador += 1

                if resultado == "V":
                    contador_vitorias += 1
                else:
                    contador_vitorias = 0

        # -------------------------
        # Visitante
        # -------------------------

        for time in df["id_visitante"].unique():

            idx = df[df["id_visitante"] == time].index

            contador = 0

            contador_vitorias = 0

            for i in idx:

                df.loc[i, "seq_sem_derrota_visitante"] = contador

                df.loc[i, "seq_vitorias_visitante"] = contador_vitorias

                resultado = df.loc[i, "resultado_visitante"]
                if resultado not in {"V", "E", "D"}:
                    continue

                if resultado == "D":

                    contador = 0

                else:

                    contador += 1

                if resultado == "V":
                    contador_vitorias += 1
                else:
                    contador_vitorias = 0

        return df

    # =====================================================
    # Tendência recente
    # =====================================================

    @staticmethod
    def calcular_head_to_head(df):

        df = df.sort_values(["data", "id_partida"]).copy()
        grupos = df.groupby(["id_mandante", "id_visitante"], sort=False)

        df["h2h_vitorias_mandante"] = grupos["resultado_mandante"].transform(
            lambda x: (x.shift() == "V").cumsum()
        )
        df["h2h_empates"] = grupos["resultado_mandante"].transform(
            lambda x: (x.shift() == "E").cumsum()
        )
        df["h2h_vitorias_visitante"] = grupos["resultado_visitante"].transform(
            lambda x: (x.shift() == "V").cumsum()
        )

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