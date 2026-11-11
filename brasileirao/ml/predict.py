"""
==========================================
Previsão das próximas partidas
==========================================
"""

from datetime import datetime

import joblib
import numpy as np
import pandas as pd
from scipy.stats import poisson
from sqlalchemy import func, text

from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine
from config import MODEL_DIR

from ml.dataset import Dataset

MODEL_PREDICTION_COLUMNS = {
    "Extra Trees": "previsao_extra_trees",
    "Árvore de Decisão": "previsao_arvore_decisao",
    "Floresta Aleatória": "previsao_floresta_aleatoria",
    "Regressao Logistica": "previsao_regressao_logistica",
    "Poisson": "previsao_poisson",
    "XGBoost": "previsao_xgboost",
}


class Predictor:

    def __init__(self):

        self.engine = get_engine()

        self.dataset = Dataset()

        artifact = joblib.load(MODEL_DIR / "best_model.pkl")
        if isinstance(artifact, dict) and "modelo" in artifact:
            self.model = artifact["modelo"]
            self.scaler = artifact.get("scaler")
            self.feature_columns = artifact["colunas"]
            self.model_name = artifact.get("modelo_nome", type(self.model).__name__)
            self.models = artifact.get("modelos", {
                self.model_name: {
                    "modelo": self.model,
                    "scaler": self.scaler,
                }
            })
            self.binary_target = artifact.get("problema") == "vitoria_mandante_vs_demais"
            self.goal_home_model = artifact.get("modelo_gols_mandante")
            self.goal_away_model = artifact.get("modelo_gols_visitante")
            self.binary_model = artifact.get("modelo_binario")
            self.binary_weight = artifact.get("peso_modelo_binario", 0.0)
            self.poisson_home_model = artifact.get("modelo_poisson_mandante")
            self.poisson_away_model = artifact.get("modelo_poisson_visitante")
            self.poisson_scaler = artifact.get("poisson_scaler")
        else:
            self.model = artifact
            self.scaler = None
            self.feature_columns = self.dataset.get_features()
            self.model_name = type(self.model).__name__
            self.models = {
                self.model_name: {
                    "modelo": self.model,
                    "scaler": None,
                }
            }
            self.binary_target = False
            self.goal_home_model = None
            self.goal_away_model = None
            self.binary_model = None
            self.binary_weight = 0.0
            self.poisson_home_model = None
            self.poisson_away_model = None
            self.poisson_scaler = None

        self._ensure_prediction_columns()

    def _ensure_prediction_columns(self):
        with self.engine.begin() as connection:
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS gols_mandante_previstos NUMERIC(6,2)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS gols_visitante_previstos NUMERIC(6,2)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS placar_mandante_previsto SMALLINT"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS placar_visitante_previsto SMALLINT"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS classe_prevista_gols VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_extra_trees VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_regressao_logistica VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_xgboost VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_arvore_decisao VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_floresta_aleatoria VARCHAR(20)"))
            connection.execute(text("ALTER TABLE previsoes ADD COLUMN IF NOT EXISTS previsao_poisson VARCHAR(20)"))

    # =====================================================
    # Próximas partidas
    # =====================================================

    def load_matches(self, include_completed=False, temporada=None):
        clauses = []
        params = {}
        if not include_completed:
            clauses.extend([
                "p.gols_mandante IS NULL OR p.gols_visitante IS NULL",
                "p.data > CURRENT_TIMESTAMP",
            ])
        if temporada is not None:
            clauses.append("p.temporada = :temporada")
            params["temporada"] = temporada
        where_clause = (
            f"WHERE {' AND '.join(f'({clause})' for clause in clauses)}"
            if clauses else ""
        )
        query = """

        SELECT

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

        {where_clause}

        ORDER BY p.data

        """

        return pd.read_sql(
            text(query.format(where_clause=where_clause)),
            self.engine,
            params=params,
        )

    # =====================================================
    # Previsões
    # =====================================================

    def predict(
        self,
        include_completed=False,
        matches=None,
        overwrite_existing=True,
        model_columns_only=False,
        overwrite_model_columns=False,
        temporada=None,
    ):

        df = (
            self.load_matches(
                include_completed=include_completed,
                temporada=temporada,
            )
            if matches is None
            else matches.copy()
        )

        if df.empty:

            print("Nenhuma partida futura encontrada.")

            return

        feature_frame = (
            df[self.feature_columns]
            .fillna(0)
            .apply(pd.to_numeric, errors="coerce")
            .fillna(0)
        )
        X = feature_frame.to_numpy(dtype=float)
        if self.scaler is not None:
            X = self.scaler.transform(X)

        probabilidades = self.model.predict_proba(X)
        classes = self.model.predict(X)
        if self.binary_model is not None:
            binary_probabilities = self.binary_model.predict_proba(feature_frame.to_numpy(dtype=float))[:, 1]
            class_indexes = {int(value): index for index, value in enumerate(self.model.classes_)}
            home_probability = probabilidades[:, class_indexes[2]]
            draw_probability = probabilidades[:, class_indexes[1]]
            away_probability = probabilidades[:, class_indexes[0]]
            non_home_probability = (draw_probability + away_probability).clip(min=1e-9)
            home_probability = self.binary_weight * binary_probabilities + (1 - self.binary_weight) * home_probability
            remaining_probability = 1 - home_probability
            draw_probability = remaining_probability * draw_probability / non_home_probability
            away_probability = remaining_probability * away_probability / non_home_probability
            probabilidades_ensemble = {
                "mandante": home_probability,
                "empate": draw_probability,
                "visitante": away_probability,
            }
        else:
            probabilidades_ensemble = None
        gols_mandante = self.goal_home_model.predict(X if self.scaler is None else feature_frame.to_numpy(dtype=float)).clip(0) if self.goal_home_model is not None else [None] * len(df)
        gols_visitante = self.goal_away_model.predict(X if self.scaler is None else feature_frame.to_numpy(dtype=float)).clip(0) if self.goal_away_model is not None else [None] * len(df)

        if hasattr(self.model, "classes_"):
            indices_classes = {
                int(classe): indice
                for indice, classe in enumerate(self.model.classes_)
            }
        else:
            indices_classes = {}

        resultado = []
        mapa_classes = {0: "D", 1: "E", 2: "V"}
        data_previsao = datetime.now()

        for i in range(len(df)):
            if probabilidades_ensemble is not None:
                valores = [
                    probabilidades_ensemble["visitante"][i],
                    probabilidades_ensemble["empate"][i],
                    probabilidades_ensemble["mandante"][i],
                ]
                classe_modelo = int(max(range(3), key=lambda indice: valores[indice]))
            else:
                classe_modelo = int(classes[i]) if hasattr(classes[i], "__int__") else classes[i]
            classe_prevista = mapa_classes.get(classe_modelo, str(classes[i]))

            if self.binary_target:
                prob_mandante = probabilidades[i][indices_classes.get(1, 0)] if 1 in indices_classes else 0.0
                prob_empate = 0.0
                prob_visitante = probabilidades[i][indices_classes.get(0, 0)] if 0 in indices_classes else 0.0
                classe_prevista = "V" if str(classes[i]) in {"1", "Mandante"} else "D" if str(classes[i]) in {"0", "Visitante"} else str(classes[i])
            else:
                if probabilidades_ensemble is not None:
                    prob_mandante = probabilidades_ensemble["mandante"][i]
                    prob_empate = probabilidades_ensemble["empate"][i]
                    prob_visitante = probabilidades_ensemble["visitante"][i]
                else:
                    prob_mandante = probabilidades[i][indices_classes.get(2, 0)] if 2 in indices_classes else 0.0
                    prob_empate = probabilidades[i][indices_classes.get(1, 0)] if 1 in indices_classes else 0.0
                    prob_visitante = probabilidades[i][indices_classes.get(0, 0)] if 0 in indices_classes else 0.0

            gols_home = round(float(gols_mandante[i]), 2) if gols_mandante[i] is not None else None
            gols_away = round(float(gols_visitante[i]), 2) if gols_visitante[i] is not None else None
            placar_home = max(0, int(round(gols_home))) if gols_home is not None else None
            placar_away = max(0, int(round(gols_away))) if gols_away is not None else None
            if placar_home is None or placar_away is None:
                classe_prevista_gols = None
            elif placar_home > placar_away:
                classe_prevista_gols = "V"
            elif placar_home < placar_away:
                classe_prevista_gols = "D"
            else:
                classe_prevista_gols = "E"
            resultado.append({
                "id_partida": df.iloc[i]["id_partida"],
                "data_previsao": data_previsao,
                "prob_mandante": float(prob_mandante),
                "prob_empate": float(prob_empate),
                "prob_visitante": float(prob_visitante),
                "classe_prevista": classe_prevista,
                "gols_mandante_previstos": gols_home,
                "gols_visitante_previstos": gols_away,
                "placar_mandante_previsto": placar_home,
                "placar_visitante_previsto": placar_away,
                "classe_prevista_gols": classe_prevista_gols,
                "modelo": self.model_name,
                "previsao_extra_trees": None,
                "previsao_regressao_logistica": None,
                "previsao_xgboost": None,
                "previsao_arvore_decisao": None,
                "previsao_floresta_aleatoria": None,
                "previsao_poisson": None,
            })

        if self.poisson_home_model is not None and self.poisson_away_model is not None:
            poisson_features = (
                self.poisson_scaler.transform(feature_frame)
                if self.poisson_scaler is not None
                else feature_frame.to_numpy(dtype=float)
            )
            home_means = np.clip(self.poisson_home_model.predict(poisson_features), 0, None)
            away_means = np.clip(self.poisson_away_model.predict(poisson_features), 0, None)
            goal_values = np.arange(13)
            prediction_column = MODEL_PREDICTION_COLUMNS["Poisson"]
            for match_index, (home_mean, away_mean) in enumerate(zip(home_means, away_means)):
                home_distribution = poisson.pmf(goal_values, home_mean)
                away_distribution = poisson.pmf(goal_values, away_mean)
                score_probabilities = np.outer(home_distribution, away_distribution)
                probabilities = np.array([
                    np.triu(score_probabilities, k=1).sum(),
                    np.trace(score_probabilities),
                    np.tril(score_probabilities, k=-1).sum(),
                ])
                probabilities /= probabilities.sum()
                resultado[match_index][prediction_column] = mapa_classes[int(probabilities.argmax())]

        for model_name, model_artifact in self.models.items():
            model = model_artifact["modelo"]
            scaler = model_artifact.get("scaler")
            model_features = scaler.transform(feature_frame) if scaler is not None else feature_frame.to_numpy(dtype=float)
            model_classes = model.predict(model_features)
            prediction_column = MODEL_PREDICTION_COLUMNS.get(model_name)
            if prediction_column is None:
                continue

            for match_index in range(len(df)):
                predicted_class = int(model_classes[match_index])
                resultado[match_index][prediction_column] = mapa_classes.get(
                    predicted_class,
                    str(predicted_class),
                )

        previsoes = pd.DataFrame(resultado)

        previsoes.to_sql(

            "previsoes",

            self.engine,

            if_exists="append",

            index=False,

            chunksize=250,

            method=lambda table, conn, keys, data_iter: self._upsert_predictions(
                table,
                conn,
                keys,
                data_iter,
                overwrite_existing,
                model_columns_only,
                overwrite_model_columns,
            )

        )

        print(f"{len(previsoes)} previsões de modelo atualizadas.")

    @staticmethod
    def _upsert_predictions(
        table,
        conn,
        keys,
        data_iter,
        overwrite_existing=True,
        model_columns_only=False,
        overwrite_model_columns=False,
    ):
        rows = [dict(zip(keys, row)) for row in data_iter]
        if not rows:
            return

        stmt = insert(table.table).values(rows)
        if overwrite_existing:
            columns_to_update = (
                set(MODEL_PREDICTION_COLUMNS.values())
                if model_columns_only
                else set(keys) - {"id_partida"}
            )
            update_values = {
                column: (
                    func.coalesce(
                        table.table.c[column],
                        getattr(stmt.excluded, column),
                    )
                    if model_columns_only and not overwrite_model_columns
                    else getattr(stmt.excluded, column)
                )
                for column in keys
                if column in columns_to_update
            }
            stmt = stmt.on_conflict_do_update(
                index_elements=["id_partida"],
                set_=update_values,
            )
        else:
            stmt = stmt.on_conflict_do_nothing(index_elements=["id_partida"])
        conn.execute(stmt)