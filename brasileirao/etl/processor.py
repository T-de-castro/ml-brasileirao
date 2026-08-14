"""
==========================================
ETL - Sincronização da API BSD
==========================================
"""

import pandas as pd
import traceback

from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine

from api.events import EventsService
from api.stats import StatsService


class ETLProcessor:

    def __init__(self):

        self.engine = get_engine()

        self.events = EventsService()

        self.stats = StatsService()

    # =====================================================
    # Sincronizar temporada
    # =====================================================

    def sync_season(self, season_id):

        print(f"\nSincronizando temporada {season_id}...\n")

        if season_id == 28:
            eventos = self.events.get_finished_events(season_id)
            eventos = self.events.get_upcoming_events(season_id)
        else:
            eventos = self.events.get_finished_events(season_id)

        print(f"{len(eventos)} partidas encontradas.")

        for evento in eventos:

            self.sync_match(evento)

        print("\nTemporada sincronizada com sucesso!")

    # =====================================================
    # Sincronizar uma partida
    # =====================================================

    def sync_match(self, event):

        # -----------------------------
        # Times
        # -----------------------------

        for team in self.events.extract_teams(event):

            self.save_team(team)

        # -----------------------------
        # Partida
        # -----------------------------

        partida = self.events.to_database(event)

        self.save_match(partida)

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

    def save_match(self, partida):

        df = pd.DataFrame([partida])

        df["data"] = pd.to_datetime(
            df["data"]
        ).dt.tz_localize(None)

        df.to_sql(

            "partidas",

            self.engine,

            if_exists="append",

            index=False,

            method=self.upsert_match

        )

    # =====================================================
    # Inserir Estatísticas
    # =====================================================

    def save_stats(self, stats):

        df = pd.DataFrame([stats])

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