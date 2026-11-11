"""Utilities for identifying duplicate league-fixture records."""

import pandas as pd


def deduplicate_fixture_records(
    frame,
    season_column,
    round_column,
    home_column,
    away_column,
    date_column,
    match_id_column,
    home_goals_column,
    away_goals_column,
):
    """Collapse same-round copies dated within one day; preserve distinct matches."""
    result = frame.copy().reset_index(drop=True)
    fixture_columns = [
        season_column,
        round_column,
        home_column,
        away_column,
    ]
    duplicate_rows = result.loc[
        result.duplicated(fixture_columns, keep=False)
    ]
    if duplicate_rows.empty:
        return result

    dates = pd.to_datetime(result[date_column], errors="coerce").dt.normalize()
    result["_has_result"] = (
        result[home_goals_column].notna()
        & result[away_goals_column].notna()
    )
    remove_indices = []
    for _, group in duplicate_rows.groupby(
        fixture_columns, dropna=False, sort=False
    ):
        group_dates = dates.loc[group.index]
        if (
            group_dates.isna().any()
            or group_dates.max() - group_dates.min() > pd.Timedelta(days=1)
        ):
            continue

        group = result.loc[group.index]
        completed = group.loc[
            group[home_goals_column].notna()
            & group[away_goals_column].notna()
        ]
        score_pairs = completed[
            [home_goals_column, away_goals_column]
        ].drop_duplicates()
        if len(score_pairs) > 1:
            raise ValueError(
                "Cópias da mesma partida têm placares divergentes; "
                "corrija os dados antes de gerar features."
            )

        ordered = group.assign(_data_normalizada=group_dates).sort_values(
            ["_has_result", "_data_normalizada", match_id_column]
        )
        remove_indices.extend(ordered.index[:-1])

    result = result.drop(index=remove_indices)
    return result.drop(columns="_has_result").reset_index(drop=True)
