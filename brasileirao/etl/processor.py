"""
==========================================
ETL - Sincronização da API BSD
==========================================
"""

import pandas as pd
import traceback

from sqlalchemy import bindparam, func, text
from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine

from api.events import EventsService
from api.stats import StatsService


class ETLProcessor:

    def __init__(self):

        self.engine = get_engine()

        self.events = EventsService()

        self.stats = StatsService()
        self._ensure_player_stats_table()

    def _ensure_player_stats_table(self):
        with self.engine.begin() as connection:
            connection.execute(text("""
                CREATE TABLE IF NOT EXISTS estatisticas_jogador (
                    id_partida INTEGER NOT NULL,
                    temporada INTEGER NOT NULL,
                    id_jogador INTEGER NOT NULL,
                    nome_jogador VARCHAR(150),
                    id_time INTEGER,
                    nome_time VARCHAR(100),
                    jogou BOOLEAN NOT NULL DEFAULT TRUE,
                    gols INTEGER NOT NULL DEFAULT 0,
                    chutes INTEGER NOT NULL DEFAULT 0,
                    chutes_no_alvo INTEGER NOT NULL DEFAULT 0,
                    xg NUMERIC(8, 3) NOT NULL DEFAULT 0,
                    passes INTEGER,
                    PRIMARY KEY (id_partida, id_jogador)
                )
            """))

    # =====================================================
    # Sincronizar temporada
    # =====================================================

    def sync_season(self, season_id, temporada=None):

        print(f"\nSincronizando temporada {season_id}...\n")

        eventos = self.events.get_season_events(season_id)

        event_ids = [evento["id"] for evento in eventos]
        if event_ids:
            season_filter = "AND temporada = :temporada" if temporada is not None else ""
            statement = text(f"""
                SELECT id_partida, gols_mandante, gols_visitante
                FROM partidas
                WHERE id_partida IN :event_ids
                  {season_filter}
            """).bindparams(bindparam("event_ids", expanding=True))
            params = {"event_ids": event_ids}
            if temporada is not None:
                params["temporada"] = temporada
            with self.engine.connect() as connection:
                registros_existentes = {
                    row.id_partida: (row.gols_mandante, row.gols_visitante)
                    for row in connection.execute(
                        statement,
                        params,
                    )
                }
        else:
            registros_existentes = {}

        eventos_novos = [
            evento for evento in eventos
            if evento["id"] not in registros_existentes
        ]
        eventos_com_placar_api = [
            evento for evento in eventos
            if evento["id"] in registros_existentes
            and (
                registros_existentes[evento["id"]][0] is None
                or registros_existentes[evento["id"]][1] is None
            )
            and evento.get("home_score") is not None
            and evento.get("away_score") is not None
        ]
        if eventos_com_placar_api:
            ids_finalizados = {
                evento["id"]
                for evento in self.events.get_finished_events(season_id)
            }
            eventos_incompletos = [
                evento for evento in eventos_com_placar_api
                if evento["id"] in ids_finalizados
            ]
        else:
            eventos_incompletos = []
        eventos_ignorados = (
            len(registros_existentes) - len(eventos_incompletos)
        )
        print(
            f"{len(eventos_novos)} partidas novas encontradas; "
            f"{len(eventos_incompletos)} partidas existentes com placar "
            f"incompleto encontradas; {eventos_ignorados} já estão completas "
            "ou ainda não constam como finalizadas na API."
        )

        estatisticas = 0
        for evento in eventos_novos:
            if self.sync_match(evento, temporada=temporada):
                estatisticas += 1
        for evento in eventos_incompletos:
            if self.sync_match(
                evento,
                temporada=temporada,
                fill_only_missing=True,
            ):
                estatisticas += 1

        print("\nTemporada sincronizada com sucesso!")
        return {
            "partidas": len(eventos_novos),
            "existentes": eventos_ignorados,
            "incompletas": len(eventos_incompletos),
            "estatisticas": estatisticas,
        }

    # =====================================================
    # Sincronizar uma partida
    # =====================================================

    def sync_match(self, event, temporada=None, fill_only_missing=False):

        # -----------------------------
        # Times
        # -----------------------------

        for team in self.events.extract_teams(event):

            self.save_team(team)

        # -----------------------------
        # Partida
        # -----------------------------

        partida = self.events.to_database(event, temporada=temporada)

        self.save_match(partida, fill_only_missing=fill_only_missing)

        # -----------------------------
        # Estatísticas
        # -----------------------------

        try:

            print("=" * 80)
            print(f"Buscando estatísticas da partida {event['id']}")

            stats_json = self.stats.get_stats(event["id"])

            estatisticas = self.stats.to_database(stats_json)

            if estatisticas is not None:
                self.save_stats(estatisticas)
                self.save_player_stats(
                    self.stats.player_records(stats_json, event, temporada=temporada)
                )
                return True
            else:
                print(
                    f"Partida {event['id']} sem estatísticas disponíveis."
                )

        except Exception:

            print("=" * 80)
            print(f"ERRO NA PARTIDA {event['id']}")
            print("=" * 80)

            traceback.print_exc()

            print("=" * 80)
        return False

    def save_player_stats(self, records):
        if not records:
            return
        frame = pd.DataFrame(records)
        for column in ["id_partida", "temporada", "id_jogador", "id_time", "gols", "chutes", "chutes_no_alvo", "passes", "xg"]:
            if column in frame:
                frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame["jogou"] = frame["jogou"].astype("boolean")
        frame.to_sql(
            "estatisticas_jogador", self.engine, if_exists="append", index=False,
            method=self.upsert_player_stats,
        )

    # =====================================================
    # Inserir Time
    # =====================================================

    def save_team(self, team):

        df = pd.DataFrame([team])

        df.to_sql(

            "times",

            self.engine,

            if_exists="append",

            index=False,

            method=self.upsert_team

        )

    # =====================================================
    # Inserir Partida
    # =====================================================

    def save_match(self, partida, fill_only_missing=False):

        df = pd.DataFrame([partida])

        df["data"] = pd.to_datetime(
            df["data"]
        ).dt.tz_localize(None)

        for column in ("id_partida", "temporada", "rodada", "id_mandante", "id_visitante", "gols_mandante", "gols_visitante"):
            df[column] = pd.to_numeric(df[column], errors="coerce").astype("Int64")

        df["is_derby"] = df["is_derby"].astype("boolean")

        df.to_sql(

            "partidas",

            self.engine,

            if_exists="append",

            index=False,

            method=(
                self.upsert_match_fill_missing
                if fill_only_missing
                else self.upsert_match
            )

        )

    # =====================================================
    # Inserir Estatísticas
    # =====================================================

    def save_stats(self, stats):

        df = pd.DataFrame([stats])

        with self.engine.begin() as connection:
            for column in df.columns:
                if column != "id_partida":
                    connection.execute(text(
                        f'ALTER TABLE estatisticas_partida ADD COLUMN IF NOT EXISTS "{column}" DOUBLE PRECISION'
                    ))

        for column in df.columns:
            if column != "id_partida":
                df[column] = pd.to_numeric(df[column], errors="coerce")

        df.to_sql(

            "estatisticas_partida",

            self.engine,

            if_exists="append",

            index=False,

            method=self.upsert_stats

        )

    # =====================================================
    # UPSERT TIMES
    # =====================================================

    @staticmethod
    def upsert_team(table, conn, keys, data_iter):

        rows = [dict(zip(keys, row)) for row in data_iter]

        stmt = insert(table.table).values(rows)

        stmt = stmt.on_conflict_do_nothing(

            index_elements=["id_time"]

        )

        conn.execute(stmt)

    # =====================================================
    # UPSERT PARTIDAS
    # =====================================================

    @staticmethod
    def upsert_match(table, conn, keys, data_iter):

        rows = [dict(zip(keys, row)) for row in data_iter]

        stmt = insert(table.table).values(rows)

        stmt = stmt.on_conflict_do_update(

            index_elements=["id_partida"],

            set_={

                c.name: c

                for c in stmt.excluded

                if c.name != "id_partida"

            }

        )

        conn.execute(stmt)

    @staticmethod
    def upsert_match_fill_missing(table, conn, keys, data_iter):
        rows = [dict(zip(keys, row)) for row in data_iter]
        stmt = insert(table.table).values(rows)
        stmt = stmt.on_conflict_do_update(
            index_elements=["id_partida"],
            set_={
                column.name: func.coalesce(
                    table.table.c[column.name],
                    getattr(stmt.excluded, column.name),
                )
                for column in stmt.excluded
                if column.name != "id_partida"
            },
        )
        conn.execute(stmt)

    # =====================================================
    # UPSERT ESTATÍSTICAS
    # =====================================================

    @staticmethod
    def upsert_stats(table, conn, keys, data_iter):

        rows = [dict(zip(keys, row)) for row in data_iter]

        stmt = insert(table.table).values(rows)

        stmt = stmt.on_conflict_do_update(

            index_elements=["id_partida"],

            set_={

                c.name: c

                for c in stmt.excluded

                if c.name != "id_estatistica"

            }

        )

        conn.execute(stmt)

    @staticmethod
    def upsert_player_stats(table, conn, keys, data_iter):
        for row in data_iter:
            values = dict(zip(keys, row))
            stmt = insert(table.table).values(values)
            stmt = stmt.on_conflict_do_update(
                index_elements=["id_partida", "id_jogador"],
                set_={column: getattr(stmt.excluded, column) for column in keys
                      if column not in {"id_partida", "id_jogador"}},
            )
            conn.execute(stmt)