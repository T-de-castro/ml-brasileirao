"""Importa estatisticas historicas do CSV para o banco operacional."""

import re
import unicodedata
from pathlib import Path

import pandas as pd
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine
from core.padrao import nomes_para_limpar


ROOT_DIR = Path(__file__).resolve().parents[1]


class StatisticsCsvImporter:
    """Converte as duas linhas de cada partida em um registro casa/fora."""

    def __init__(self, source_path=None, matches_path=None):
        self.engine = get_engine()
        self.source_path = Path(source_path or ROOT_DIR / "data" / "Estatisticas.csv")
        self.matches_path = Path(matches_path or ROOT_DIR / "data" / "Brasileiro 2025.csv")

    @staticmethod
    def _team_key(value):
        value = nomes_para_limpar.get(str(value).replace("\xa0", " ").strip(), str(value).strip())
        value = unicodedata.normalize("NFKD", value)
        return "".join(char for char in value if not unicodedata.combining(char)).lower()

    @staticmethod
    def _number(value):
        if pd.isna(value) or str(value).strip() == "":
            return None
        cleaned = re.sub(r"[^0-9,.-]", "", str(value)).replace(",", ".")
        try:
            return float(cleaned)
        except ValueError:
            return None

    def _database_matches(self):
        query = """
            SELECT p.id_partida, p.temporada, p.rodada, p.data,
                   home.nome AS mandante, away.nome AS visitante
            FROM partidas p
            JOIN times home ON home.id_time = p.id_mandante
            JOIN times away ON away.id_time = p.id_visitante
        """
        matches = pd.read_sql(query, self.engine)
        matches["data"] = pd.to_datetime(matches["data"]).dt.date
        matches["chave"] = matches.apply(
            lambda row: (
                int(row["temporada"]), int(row["rodada"]), row["data"],
                self._team_key(row["mandante"]), self._team_key(row["visitante"])
            ),
            axis=1,
        )
        return matches.set_index("chave")["id_partida"].to_dict()

    def load(self):
        stats = pd.read_csv(self.source_path, encoding="utf-8")
        matches = pd.read_csv(self.matches_path, encoding="latin1")
        matches["data"] = pd.to_datetime(matches["data"], dayfirst=True)
        matches["mandante"] = matches["mandante"].map(self._team_key)
        matches["visitante"] = matches["visitante"].map(self._team_key)
        matches["temporada"] = matches["data"].dt.year

        database_ids = self._database_matches()
        records = []
        missing = []

        for partida_id, partida_stats in stats.groupby("partida_id", sort=False):
            partida = matches[matches["ID"] == partida_id]
            if partida.empty:
                missing.append(int(partida_id))
                continue
            partida = partida.iloc[0]
            chave = (
                int(partida["temporada"]), int(partida["rodata"]), partida["data"].date(),
                partida["mandante"], partida["visitante"]
            )
            id_partida = database_ids.get(chave)
            if id_partida is None:
                missing.append(int(partida_id))
                continue

            by_team = {
                self._team_key(row["clube"]): row
                for _, row in partida_stats.iterrows()
            }
            home = by_team.get(partida["mandante"])
            away = by_team.get(partida["visitante"])
            if home is None or away is None:
                missing.append(int(partida_id))
                continue

            def value(row, column):
                return self._number(row[column])

            records.append({
                "id_partida": int(id_partida),
                "posse_mandante": value(home, "posse_de_bola"),
                "posse_visitante": value(away, "posse_de_bola"),
                "chutes_mandante": value(home, "chutes"),
                "chutes_visitante": value(away, "chutes"),
                "chutes_gol_mandante": value(home, "chutes_no_alvo"),
                "chutes_gol_visitante": value(away, "chutes_no_alvo"),
                "passes_mandante": value(home, "passes"),
                "passes_visitante": value(away, "passes"),
                "escanteios_mandante": value(home, "escanteios"),
                "escanteios_visitante": value(away, "escanteios"),
                "faltas_mandante": value(home, "faltas"),
                "faltas_visitante": value(away, "faltas"),
                "cartoes_amarelos_mandante": value(home, "cartao_amarelo"),
                "cartoes_amarelos_visitante": value(away, "cartao_amarelo"),
                "cartoes_vermelhos_mandante": value(home, "cartao_vermelho"),
                "cartoes_vermelhos_visitante": value(away, "cartao_vermelho"),
                "impedimentos_mandante": value(home, "impedimentos"),
                "impedimentos_visitante": value(away, "impedimentos"),
                "precisao_passes_mandante": value(home, "precisao_passes"),
                "precisao_passes_visitante": value(away, "precisao_passes"),
            })

        if missing:
            raise ValueError(f"Nao foi possivel associar {len(missing)} partidas")
        return pd.DataFrame(records)

    def import_all(self):
        frame = self.load()
        columns = list(frame.columns)
        with self.engine.begin() as conn:
            for column in columns:
                if column != "id_partida":
                    conn.execute(text(f'ALTER TABLE estatisticas_partida ADD COLUMN IF NOT EXISTS "{column}" DOUBLE PRECISION'))
        frame.to_sql(
            "estatisticas_partida", self.engine, if_exists="append", index=False,
            chunksize=1, method=self._upsert,
        )
        return len(frame)

    @staticmethod
    def _upsert(table, conn, keys, data_iter):
        for row in data_iter:
            values = dict(zip(keys, row))
            stmt = insert(table.table).values(values)
            stmt = stmt.on_conflict_do_update(
                index_elements=["id_partida"],
                set_={column: getattr(stmt.excluded, column) for column in keys if column != "id_partida"},
            )
            conn.execute(stmt)