"""Walk-forward comparison of training windows and V/E/D classifiers."""

from pathlib import Path

import pandas as pd
from sklearn.ensemble import ExtraTreesClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from config import CURRENT_SEASON, MODEL_DIR
from core.fixtures import deduplicate_fixture_records


TRAINING_START_YEARS = (2015, 2018, 2020, 2022)
VALIDATION_YEARS = (2023, 2024, 2025, 2026)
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


def create_classifiers(fast=False):
    tree_estimators = 180 if fast else 1800
    boost_estimators = 160 if fast else 800
    return {
        "Extra Trees": ExtraTreesClassifier(
            n_estimators=tree_estimators,
            random_state=42,
            min_samples_leaf=3,
            max_features="sqrt",
            n_jobs=-1,
        ),
        "Árvore de Decisão": DecisionTreeClassifier(
            random_state=44,
            class_weight="balanced",
            min_samples_leaf=5,
        ),
        "Floresta Aleatória": RandomForestClassifier(
            n_estimators=tree_estimators,
            random_state=45,
            class_weight="balanced_subsample",
            max_features="sqrt",
            n_jobs=-1,
        ),
        "Regressao Logistica": LogisticRegression(
            max_iter=8000,
            class_weight="balanced",
            solver="lbfgs",
        ),
        "XGBoost": XGBClassifier(
            n_estimators=boost_estimators,
            learning_rate=0.04,
            max_depth=7,
            subsample=0.9,
            colsample_bytree=0.9,
            reg_lambda=1.5,
            objective="multi:softprob",
            num_class=3,
            random_state=42,
        ),
    }


def prepare_production_frame(frame):
    base = frame.loc[
        frame["gols_mandante"].notna() & frame["gols_visitante"].notna()
    ].copy()
    base = base.rename(
        columns={"temporada": "ano_temporada", "resultado": "resultado_mandante"}
    )
    base = deduplicate_fixture_records(
        base,
        season_column="ano_temporada",
        round_column="rodada",
        home_column="id_mandante",
        away_column="id_visitante",
        date_column="data",
        match_id_column="id_partida",
        home_goals_column="gols_mandante",
        away_goals_column="gols_visitante",
    )
    base["resultado_visitante"] = base["resultado_mandante"].map(
        {"V": "D", "D": "V", "E": "E"}
    )
    base = base.rename(columns={
        "media_estat_chutes_mandante": "media_chutes_mandante",
        "media_estat_chutes_visitante": "media_chutes_visitante",
        "media_estat_passes_mandante": "media_passes_mandante",
        "media_estat_passes_visitante": "media_passes_visitante",
        "media_estat_escanteios_mandante": "media_escanteios_mandante",
        "media_estat_escanteios_visitante": "media_escanteios_visitante",
        "media_estat_faltas_mandante": "media_faltas_mandante",
        "media_estat_faltas_visitante": "media_faltas_visitante",
        "media_estat_cartao_amarelo_mandante": "media_cartoes_amarelos_mandante",
        "media_estat_cartao_amarelo_visitante": "media_cartoes_amarelos_visitante",
        "media_estat_impedimentos_mandante": "media_impedimentos_mandante",
        "media_estat_impedimentos_visitante": "media_impedimentos_visitante",
    })
    return base


def compare_training_windows(frame=None):
    from ml.dataset import Dataset

    base = prepare_production_frame(frame if frame is not None else Dataset().load())
    base = base.loc[base["ano_temporada"] >= min(TRAINING_START_YEARS)].copy()
    feature_columns = [column for column in FEATURE_COLUMNS if column in base.columns]
    if not feature_columns:
        raise ValueError("Nenhuma feature reconhecida foi encontrada no dataset.")

    validation_years = [
        year for year in VALIDATION_YEARS
        if (base["ano_temporada"] == year).any()
    ]
    complete_validation_years = [
        year for year in validation_years if year < CURRENT_SEASON
    ]
    if not complete_validation_years:
        raise ValueError(
            "Não há temporadas completas anteriores para selecionar o modelo."
        )

    mapping = {"D": 0, "E": 1, "V": 2}
    scores = []
    for validation_year in validation_years:
        test = base.loc[base["ano_temporada"] == validation_year].copy()
        y_test = test["resultado_mandante"].map(mapping)
        x_test = test[feature_columns].apply(pd.to_numeric, errors="coerce").fillna(0)
        for start_year in TRAINING_START_YEARS:
            train = base.loc[
                (base["ano_temporada"] >= start_year)
                & (base["ano_temporada"] < validation_year)
            ].copy()
            if train.empty:
                raise ValueError(
                    f"Sem partidas para treino desde {start_year} antes de {validation_year}."
                )
            y_train = train["resultado_mandante"].map(mapping)
            x_train = train[feature_columns].apply(
                pd.to_numeric, errors="coerce"
            ).fillna(0)
            baseline_class = y_train.mode().iloc[0]
            baseline_accuracy = accuracy_score(
                y_test, [baseline_class] * len(y_test)
            )
            baseline_balanced_accuracy = balanced_accuracy_score(
                y_test, [baseline_class] * len(y_test)
            )
            scaler = StandardScaler().fit(x_train)
            x_train_scaled = scaler.transform(x_train)
            x_test_scaled = scaler.transform(x_test)

            for model_name, model in create_classifiers(fast=True).items():
                uses_scaler = model_name == "Regressao Logistica"
                model.fit(
                    x_train_scaled if uses_scaler else x_train.to_numpy(dtype=float),
                    y_train,
                )
                predicted = model.predict(
                    x_test_scaled if uses_scaler else x_test.to_numpy(dtype=float)
                )
                scores.append({
                    "inicio_treino": start_year,
                    "modelo": model_name,
                    "temporada_validacao": validation_year,
                    "partidas": len(test),
                    "assertividade": accuracy_score(y_test, predicted),
                    "assertividade_balanceada": balanced_accuracy_score(
                        y_test, predicted
                    ),
                    "baseline_majoritaria": baseline_accuracy,
                    "baseline_balanceada": baseline_balanced_accuracy,
                })

    folds = pd.DataFrame(scores)
    summary = (
        folds.groupby(["inicio_treino", "modelo"], as_index=False)
        .agg(partidas_avaliadas=("partidas", "sum"))
    )
    complete_folds = folds.loc[
        folds["temporada_validacao"].isin(complete_validation_years)
    ]
    complete_summary = (
        complete_folds.groupby(["inicio_treino", "modelo"], as_index=False)
        .agg(
            assertividade_media=("assertividade", "mean"),
            assertividade_balanceada_media=(
                "assertividade_balanceada",
                "mean",
            ),
            baseline_media=("baseline_majoritaria", "mean"),
            baseline_balanceada_media=("baseline_balanceada", "mean"),
            temporadas_completas=("temporada_validacao", "nunique"),
        )
    )
    summary = summary.merge(
        complete_summary,
        on=["inicio_treino", "modelo"],
        how="left",
        validate="one_to_one",
    )
    by_season = folds.pivot(
        index=["inicio_treino", "modelo"],
        columns="temporada_validacao",
        values="assertividade",
    )
    by_season.columns = [f"assertividade_{year}" for year in by_season.columns]
    summary = summary.merge(
        by_season.reset_index(),
        on=["inicio_treino", "modelo"],
        how="left",
        validate="one_to_one",
    )
    balanced_by_season = folds.pivot(
        index=["inicio_treino", "modelo"],
        columns="temporada_validacao",
        values="assertividade_balanceada",
    )
    balanced_by_season.columns = [
        f"assertividade_balanceada_{year}"
        for year in balanced_by_season.columns
    ]
    summary = summary.merge(
        balanced_by_season.reset_index(),
        on=["inicio_treino", "modelo"],
        how="left",
        validate="one_to_one",
    )
    summary = summary.sort_values(
        ["assertividade_media", "inicio_treino", "modelo"],
        ascending=[False, False, True],
    ).reset_index(drop=True)

    output_path = Path(MODEL_DIR) / "training_window_comparison.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    summary.to_csv(output_path, index=False)
    return summary, output_path


if __name__ == "__main__":
    comparison, report_path = compare_training_windows()
    print(comparison.to_string(index=False, formatters={
        "assertividade_media": "{:.2%}".format,
        "assertividade_balanceada_media": "{:.2%}".format,
        "baseline_media": "{:.2%}".format,
        "baseline_balanceada_media": "{:.2%}".format,
        **{
            column: "{:.2%}".format
            for column in comparison.columns
            if column.startswith("assertividade_")
        },
    }))
    winner = comparison.iloc[0]
    print(
        f"\nMelhor combinação: treino desde {int(winner['inicio_treino'])}, "
        f"{winner['modelo']} — "
        f"assertividade média nas temporadas completas "
        f"{winner['assertividade_media']:.2%}."
    )
    print(f"Relatório salvo em {report_path}.")
