"""Importa as partidas das planilhas para o banco do projeto."""

import sys
import unicodedata
from pathlib import Path

import pandas as pd
from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine

ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from core.padrao import mapa_times, nomes_para_limpar


class SpreadsheetImporter:
    """Converte a planilha historica para o modelo do banco do projeto."""

    def __init__(self, source_path=None):
        self.engine = get_engine()
        self.source_path = Path(source_path or ROOT_DIR / "data" / "Brasileiro 2025.csv")

    @staticmethod
    def _normalize_team(name):
        name = str(name).replace("\xa0", " ").strip()
        return nomes_para_limpar.get(name, name)

    @staticmethod
    def _team_key(name):
        value = unicodedata.normalize("NFKD", str(name).strip().lower())
        return "".join(char for char in value if not unicodedata.combining(char))

    @classmethod
    def _canonical_name(cls, name):
        aliases = {
            "sport": "Sport Recife",
            "america-mg": "América Mineiro",
            "america mg": "América Mineiro",
            "avai": "Avaí",
            "criciuma": "Criciúma",
            "parana": "Paraná Clube",
        }
        return aliases.get(cls._team_key(name), name)

    @staticmethod
    def _team_ids(names):
        ids = {}
        next_id = max(mapa_times.values()) + 1
        for name in sorted(set(names)):
            if name not in ids:
                ids[name] = next_id
                next_id += 1
        return ids

    def load(self):
        frame = pd.read_csv(self.source_path, encoding="latin1")
        frame.columns = frame.columns.str.lower()

        required = {
            "rodata", "data", "mandante", "visitante",
            "mandante_placar", "visitante_placar",
        }
        missing = required.difference(frame.columns)
        if missing:
            raise ValueError(f"Colunas ausentes na planilha: {sorted(missing)}")

        frame = frame.rename(columns={"rodata": "rodada"})
        frame["mandante"] = frame["mandante"].map(self._normalize_team).map(self._canonical_name)
        frame["visitante"] = frame["visitante"].map(self._normalize_team).map(self._canonical_name)
        frame["data"] = pd.to_datetime(frame["data"], dayfirst=True, errors="coerce")
        frame["gols_mandante"] = pd.to_numeric(frame["mandante_placar"], errors="coerce")
        frame["gols_visitante"] = pd.to_numeric(frame["visitante_placar"], errors="coerce")
        frame["temporada"] = frame["data"].dt.year
        frame["rodada"] = pd.to_numeric(frame["rodada"], errors="coerce")

        invalid = frame[frame[["data", "gols_mandante", "gols_visitante", "rodada"]].isna().any(axis=1)]
        if not invalid.empty:
            raise ValueError(f"A planilha possui {len(invalid)} partidas invalidas")

        frame = frame.sort_values(["data", "rodada", "id"]).reset_index(drop=True)
        frame["id_partida"] = (
            frame.groupby("temporada").cumcount() + 1 + frame["temporada"] * 1000
        ).astype(int)
        existing = pd.read_sql("SELECT id_time, nome FROM times", self.engine)
        ids_by_key = {
            self._team_key(row.nome): int(row.id_time)
            for row in existing.itertuples()
        }
        ids = self._team_ids(frame["mandante"].tolist() + frame["visitante"].tolist())
        ids = {
            name: ids_by_key.get(self._team_key(name), team_id)
            for name, team_id in ids.items()
        }
        frame["id_mandante"] = frame["mandante"].map(ids).astype(int)
        frame["id_visitante"] = frame["visitante"].map(ids).astype(int)
        return frame, ids

    def import_all(self):
        frame, team_ids = self.load()
        existing_ids = set(pd.read_sql("SELECT id_partida FROM partidas", self.engine)["id_partida"].astype(int))
        teams = pd.DataFrame(
            [
                {"id_time": team_id, "nome": name, "sigla": None}
                for name, team_id in team_ids.items()
            ]
        )
        matches = frame[
            [
                "id_partida", "temporada", "rodada", "data",
                "id_mandante", "id_visitante", "gols_mandante",
                "gols_visitante",
            ]
        ].copy()
        matches["is_derby"] = False

        teams.to_sql("times", self.engine, if_exists="append", index=False, chunksize=500, method=self._upsert_team)
        matches.to_sql("partidas", self.engine, if_exists="append", index=False, chunksize=500, method=self._upsert_match)
        match_ids = set(matches["id_partida"].astype(int))
        return {
            "total": len(matches),
            "novas": len(match_ids - existing_ids),
            "existentes": len(match_ids & existing_ids),
        }

    @staticmethod
    def _upsert_team(table, conn, keys, data_iter):
        rows = [dict(zip(keys, row)) for row in data_iter]
        stmt = insert(table.table).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id_time"],
            set_={"nome": stmt.excluded.nome, "sigla": stmt.excluded.sigla},
        )
        conn.execute(stmt)

    @staticmethod
    def _upsert_match(table, conn, keys, data_iter):
        rows = [dict(zip(keys, row)) for row in data_iter]
        stmt = insert(table.table).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id_partida"],
            set_={column: getattr(stmt.excluded, column) for column in keys if column != "id_partida"},
        )
        conn.execute(stmt)