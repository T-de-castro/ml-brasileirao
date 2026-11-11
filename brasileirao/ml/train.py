"""Treina os modelos de resultado e de gols usando apenas dados pre-jogo."""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import accuracy_score, classification_report, mean_absolute_error
from sklearn.preprocessing import StandardScaler

from dados_2025 import df_2025
from config import MODEL_DIR
from config import (
    BEST_PRODUCTION_MODEL,
    CURRENT_SEASON,
    ML_ENV,
    TRAIN_START_YEAR,
)
from ml.dataset import Dataset
from ml.model_selection import (
    compare_training_windows,
    create_classifiers,
    prepare_production_frame,
)


ROOT_DIR = Path(__file__).resolve().parent
RESULT_MAP = {0: "D", 1: "E", 2: "V"}

FEATURE_COLUMNS = [
    "media_gols_mandante", "media_gols_visitante",
    "media_gols_sofridos_mandante", "media_gols_sofridos_visitante",
    "media5_gols_mandante", "media5_gols_visitante",
    "media5_gols_sofridos_mandante", "media5_gols_sofridos_visitante",
    "media_pontos_mandante", "media_pontos_visitante",
    "seq_vitorias_mandante", "seq_vitorias_visitante",
    "seq_sem_derrota_mandante", "seq_sem_derrota_visitante",
    "vitorias_mandante", "vitorias_visitante",
    "tendencia_pontos_mandante", "tendencia_pontos_visitante",
    "h2h_vitorias_mandante", "h2h_empates", "h2h_vitorias_visitante",
    "diff_ataque", "diff_defesa", "diff_pontos",
    "rodada", "id_mandante", "id_visitante",
    "media_chutes_mandante", "media_chutes_visitante",
    "media_passes_mandante", "media_passes_visitante",
    "media_escanteios_mandante", "media_escanteios_visitante",
    "media_faltas_mandante", "media_faltas_visitante",
    "media_cartoes_amarelos_mandante", "media_cartoes_amarelos_visitante",
    "media_impedimentos_mandante", "media_impedimentos_visitante",
]


def adicionar_features_historicas(df):
    """Cria variaveis disponiveis antes do inicio de cada partida."""
    df = df.copy().sort_values(["ano_temporada", "data", "rodada"]).reset_index(drop=True)
    df["pontos_resultado_mandante"] = df["resultado_mandante"].map({"V": 3, "E": 1, "D": 0})
    df["pontos_resultado_visitante"] = df["resultado_visitante"].map({"V": 3, "E": 1, "D": 0})
    df["diff_pontos"] = df["media_pontos_mandante"] - df["media_pontos_visitante"]
    df["diff_gols"] = df["media_gols_mandante"] - df["media_gols_visitante"]
    df["diff_ataque"] = df["media_gols_mandante"] - df["media_gols_sofridos_visitante"]
    df["diff_defesa"] = df["media_gols_visitante"] - df["media_gols_sofridos_mandante"]
    df["home_form_bias"] = df["diff_pontos"]
    df["strength_gap"] = (
        df["media_pontos_mandante"] + 0.5 * df["seq_sem_derrota_mandante"] + 0.3 * df["vitorias_mandante"]
        - df["media_pontos_visitante"] - 0.5 * df["seq_sem_derrota_visitante"] - 0.3 * df["vitorias_visitante"]
    )

    for team_col, side, goals_for, goals_against, result_col, points_col in [
        ("idMandante", "mandante", "gols_mandante", "gols_visitante", "resultado_mandante", "pontos_resultado_mandante"),
        ("idVisitante", "visitante", "gols_visitante", "gols_mandante", "resultado_visitante", "pontos_resultado_visitante"),
    ]:
        grouped = df.groupby(team_col)
        df[f"last5_goals_{side}"] = grouped[goals_for].transform(lambda values: values.shift().rolling(5, min_periods=1).mean())
        df[f"last5_goals_against_{side}"] = grouped[goals_against].transform(lambda values: values.shift().rolling(5, min_periods=1).mean())
        df[f"last5_points_{side}"] = grouped[points_col].transform(lambda values: values.shift().rolling(5, min_periods=1).mean())
        df[f"last5_wins_{side}"] = grouped[result_col].transform(lambda values: values.shift().map({"V": 1, "E": 0, "D": 0}).rolling(5, min_periods=1).sum())
        df[f"last5_draws_{side}"] = grouped[result_col].transform(lambda values: values.shift().map({"V": 0, "E": 1, "D": 0}).rolling(5, min_periods=1).sum())
        df[f"last5_losses_{side}"] = grouped[result_col].transform(lambda values: values.shift().map({"V": 0, "E": 0, "D": 1}).rolling(5, min_periods=1).sum())

    for name in ["goals", "goals_against", "points", "wins", "draws", "losses"]:
        df[f"diff_last5_{name}"] = df[f"last5_{name}_mandante"] - df[f"last5_{name}_visitante"]
    return df.fillna(0)


def train_models(train_before_round=None, fast_backfill=False, auto_select=True):
    comparison = None
    report_path = None
    selection_metrics = None
    train_start_year = TRAIN_START_YEAR
    selected_production_model = BEST_PRODUCTION_MODEL

    if ML_ENV == "production":
        base = prepare_production_frame(Dataset().load())
        should_select = (
            auto_select
            and train_before_round is None
            and not fast_backfill
        )
        if should_select:
            comparison, report_path = compare_training_windows(base)
            winner = comparison.iloc[0]
            train_start_year = int(winner["inicio_treino"])
            selected_production_model = winner["modelo"]
            selection_metrics = {
                "assertividade_media": float(winner["assertividade_media"]),
                "assertividade_balanceada_media": float(
                    winner["assertividade_balanceada_media"]
                ),
                "baseline_media": float(winner["baseline_media"]),
                "temporadas_completas": int(winner["temporadas_completas"]),
            }
        elif train_before_round is None and not fast_backfill:
            artifact_path = MODEL_DIR / "best_model.pkl"
            if artifact_path.exists():
                previous_artifact = joblib.load(artifact_path)
                if isinstance(previous_artifact, dict):
                    train_start_year = int(
                        previous_artifact.get(
                            "inicio_treino", TRAIN_START_YEAR
                        )
                    )
                    selected_production_model = previous_artifact.get(
                        "modelo_nome", BEST_PRODUCTION_MODEL
                    )
                    selection_metrics = previous_artifact.get(
                        "metricas_validacao_walk_forward"
                    )
        base = base[base["ano_temporada"] >= train_start_year].copy()
        if train_before_round is not None:
            base = base.loc[
                ~(
                    (base["ano_temporada"] == CURRENT_SEASON)
                    & (base["rodada"] >= train_before_round)
                )
            ].copy()
    else:
        base = adicionar_features_historicas(df_2025.copy())
    feature_columns = [column for column in FEATURE_COLUMNS if column in base.columns]
    if ML_ENV == "production":
        train = base.copy()
        test = base.iloc[0:0].copy()
    else:
        train = base[base["ano_temporada"].between(2015, 2024)].copy()
        test = base[base["ano_temporada"] == 2025].copy()
    x_train, x_test = train[feature_columns], test[feature_columns]
    x_train = x_train.loc[:, ~x_train.columns.duplicated()].apply(pd.to_numeric, errors="coerce")
    x_test = x_test.loc[:, ~x_test.columns.duplicated()].apply(pd.to_numeric, errors="coerce")
    feature_columns = x_train.columns.tolist()
    x_train = x_train.fillna(0)
    x_test = x_test.fillna(0)
    x_train_values = x_train.to_numpy(dtype=float)
    x_test_values = x_test.to_numpy(dtype=float)
    mapping = {"D": 0, "E": 1, "V": 2}
    y_train = train["resultado_mandante"].map(mapping)
    y_test = test["resultado_mandante"].map(mapping)
    goal_estimators = 180 if fast_backfill else 1200

    scaler = StandardScaler()
    x_train_scaled = scaler.fit_transform(x_train)
    x_test_scaled = scaler.transform(x_test) if len(test) else []
    classifiers = create_classifiers(fast=fast_backfill)
    trained = {}
    for name, model in classifiers.items():
        uses_scaler = name == "Regressao Logistica"
        model.fit(x_train_scaled if uses_scaler else x_train_values, y_train)
        predicted = model.predict(x_test_scaled if uses_scaler else x_test_values) if len(test) else []
        score = accuracy_score(y_test, predicted) if len(test) else 0.0
        trained[name] = (model, score, uses_scaler)
        if ML_ENV != "production":
            print(f"Acuracia {name}: {score:.4f}")

    if ML_ENV == "production":
        if selected_production_model not in trained:
            raise ValueError(
                f"Modelo de produção desconhecido: {selected_production_model}."
            )
        best_name = selected_production_model
        best_model, _, uses_scaler = trained[best_name]
    else:
        best_name, (best_model, _, uses_scaler) = max(
            trained.items(), key=lambda item: item[1][1]
        )
    best_predictions = (
        best_model.predict(x_test_scaled if uses_scaler else x_test_values)
        if len(test) else []
    )
    best_accuracy = accuracy_score(y_test, best_predictions) if len(test) else None
    if ML_ENV != "production":
        print(f"Acuracia do modelo selecionado: {best_accuracy:.4f}")
    goal_home = ExtraTreesRegressor(n_estimators=goal_estimators, random_state=42, min_samples_leaf=3, max_features="sqrt", n_jobs=-1)
    goal_away = ExtraTreesRegressor(n_estimators=goal_estimators, random_state=43, min_samples_leaf=3, max_features="sqrt", n_jobs=-1)
    goal_home.fit(x_train_values, train["gols_mandante"])
    goal_away.fit(x_train_values, train["gols_visitante"])
    poisson_home = PoissonRegressor(alpha=0.5, max_iter=500)
    poisson_away = PoissonRegressor(alpha=0.5, max_iter=500)
    poisson_scaler = StandardScaler()
    x_train_poisson = poisson_scaler.fit_transform(x_train)
    poisson_home.fit(x_train_poisson, train["gols_mandante"])
    poisson_away.fit(x_train_poisson, train["gols_visitante"])
    home_goals = goal_home.predict(x_test_values) if len(test) else []
    away_goals = goal_away.predict(x_test_values) if len(test) else []
    mae_home = mean_absolute_error(test["gols_mandante"], home_goals) if len(test) else None
    mae_away = mean_absolute_error(test["gols_visitante"], away_goals) if len(test) else None
    if ML_ENV != "production":
        print(f"MAE gols mandante: {mae_home:.4f}")
        print(f"MAE gols visitante: {mae_away:.4f}")

    predicted_labels = [RESULT_MAP[int(value)] for value in best_predictions]
    if ML_ENV != "production":
        print(f"Melhor modelo V/E/D: {best_name} ({best_accuracy:.4f})")
        print(classification_report([RESULT_MAP[int(value)] for value in y_test], predicted_labels, labels=["V", "E", "D"], target_names=["V", "E", "D"], zero_division=0))
    joblib.dump({
        "modelo": best_model,
        "scaler": scaler if uses_scaler else None,
        "colunas": feature_columns,
        "modelo_nome": best_name,
        "acuracia": best_accuracy,
        "ambiente": ML_ENV,
        "temporada_operacao": CURRENT_SEASON,
        "inicio_treino": train_start_year if ML_ENV == "production" else None,
        "metricas_validacao_walk_forward": selection_metrics,
        "problema": "resultado_mandante_v_e_d",
        "modelos": {
            name: {
                "modelo": model,
                "scaler": scaler if uses_model_scaler else None,
            }
            for name, (model, _, uses_model_scaler) in trained.items()
        },
        "modelo_binario": None,
        "peso_modelo_binario": 0.0,
        "acuracia_ensemble": best_accuracy,
        "modelo_gols_mandante": goal_home,
        "modelo_gols_visitante": goal_away,
        "modelo_poisson_mandante": poisson_home,
        "modelo_poisson_visitante": poisson_away,
        "poisson_scaler": poisson_scaler,
        "modelo_gols_nome": "Extra Trees Regressor",
        "gols_arredondados": True,
    }, MODEL_DIR / "best_model.pkl")
    print("Modelos salvos em best_model.pkl")
    return {
        "modelo": best_name,
        "acuracia": best_accuracy,
        "mae_mandante": mae_home,
        "mae_visitante": mae_away,
        "inicio_treino": train_start_year if ML_ENV == "production" else None,
        "comparacao": comparison,
        "relatorio_comparacao": str(report_path) if report_path else None,
    }


if __name__ == "__main__":
    train_models()