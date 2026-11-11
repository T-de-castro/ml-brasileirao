"""
==========================================
Serviços de Partidas (Events)
==========================================
"""

from api.client import BSDClient
from config import LEAGUE_ID


class EventsService:

    def __init__(self):

        self.client = BSDClient()

    # =====================================================
    # Buscar uma partida
    # =====================================================

    def get_event(self, event_id: int):

        return self.client.get(
            f"/events/{event_id}/"
        )

    # =====================================================
    # Buscar todas as partidas de uma temporada
    # =====================================================

    def get_season_events(self, season_id: int):

        return self.client.get_all_pages(

            "/events/",

            params={
                "league_id": LEAGUE_ID,
                "season_id": season_id
            }

        )

    # =====================================================
    # Buscar partidas finalizadas
    # =====================================================

    def get_finished_events(self, season_id: int):

        return self.client.get_all_pages(

            "/events/",

            params={
                "league_id": LEAGUE_ID,
                "season_id": season_id,
                "status": "finished"
            }

        )

    # =====================================================
    # Buscar partidas futuras
    # =====================================================

    def get_upcoming_events(self, season_id: int):

        return self.client.get_all_pages(

            "/events/",

            params={
                "league_id": LEAGUE_ID,
                "season_id": season_id,
                "status": "upcoming"
            }

        )

    # =====================================================
    # Converter JSON em registro do banco
    # =====================================================

    @staticmethod
    def to_database(event, temporada=None):
        return {

            "id_partida": event["id"],

            "temporada": temporada if temporada is not None else event["season_id"],

            "rodada": event["round_number"],

            "data": event["event_date"],

            "id_mandante": event["home_team_id"],

            "id_visitante": event["away_team_id"],

            "gols_mandante": event["home_score"],

            "gols_visitante": event["away_score"],

            "is_derby": event["is_local_derby"]

        }

    # =====================================================
    # Times encontrados
    # =====================================================

    @staticmethod
    def extract_teams(event):

        return [

            {

                "id_time": event["home_team_id"],

                "nome": event["home_team"],

                "sigla": None

            },

            {

                "id_time": event["away_team_id"],

                "nome": event["away_team"],

                "sigla": None

            }

        ]