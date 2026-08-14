"""
==========================================
Previsão das próximas partidas
==========================================
"""

import joblib
import pandas as pd

from sqlalchemy import text

from database.db import get_engine

from ml.dataset import Dataset


class Predictor:

    def __init__(self):

        self.engine = get_engine()

        self.dataset = Dataset()

        self.model = joblib.load("best_model.pkl")

    # =====================================================
    # Próximas partidas
    # =====================================================

    def load_matches(self):

        query = """

        SELECT

            p.id_partida,

            p.data,

            t1.nome AS mandante,

            t2.nome AS visitante,

            f.*

        FROM partidas p

        INNER JOIN features f

            ON p.id_partida=f.id_partida

        INNER JOIN times t1

            ON p.id_mandante=t1.id_time

        INNER JOIN times t2

            ON p.id_visitante=t2.id_time

        WHERE

            p.gols_mandante IS NULL

        ORDER BY p.data

        """

        return pd.read_sql(query, self.engine)

    # =====================================================
    # Previsões
    # =====================================================

    def predict(self):

        df = self.load_matches()

        if df.empty:

            print("Nenhuma partida futura encontrada.")

            return

        X = df[self.dataset.get_features()].fillna(0)

        probabilidades = self.model.predict_proba(X)

        classes = self.model.predict(X)

        resultado = []

        mapa = {

            2: "Mandante",

            1: "Empate",

            0: "Visitante"

        }

        for i in range(len(df)):

            resultado.append({

                "id_partida": df.iloc[i]["id_partida"],

                "prob_mandante": probabilidades[i][2],

                "prob_empate": probabilidades[i][1],

                "prob_visitante": probabilidades[i][0],

                "classe_prevista": mapa[classes[i]],

                "modelo": type(self.model).__name__

            })

        previsoes = pd.DataFrame(resultado)

        with self.engine.begin() as conn:

            conn.execute(text("TRUNCATE TABLE previsoes RESTART IDENTITY"))

        previsoes.to_sql(

            "previsoes",

            self.engine,

            if_exists="append",

            index=False

        )

        print()

        print(previsoes)

        print()

        print("Previsões atualizadas.")