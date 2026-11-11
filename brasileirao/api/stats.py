"""
==========================================
Serviços de Estatísticas das Partidas
==========================================
"""

from api.client import BSDClient


class StatsService:

    def __init__(self):

        self.client = BSDClient()

    # =====================================================
    # Buscar estatísticas de uma partida
    # =====================================================

    def get_stats(self, event_id: int):

        return self.client.get(
            f"/events/{event_id}/stats/"
        )

    # =====================================================
    # Converter JSON para tabela estatisticas_partida
    # =====================================================

    @staticmethod
    def to_database(stats):

        if not stats:
            return None

        home = stats.get("stats", {}).get("home", {})
        away = stats.get("stats", {}).get("away", {})

        # Se não existem estatísticas reais
        if not home and not away:
            return None

        def converter_numero(valor):
            if valor is None:
                return None

            try:
                return float(valor)
            except (ValueError, TypeError):
                return None

        return {
            "id_partida": stats["event_id"],

            "posse_mandante": converter_numero(
                home.get("ball_possession")
            ),

            "posse_visitante": converter_numero(
                away.get("ball_possession")
            ),

            "chutes_mandante": converter_numero(
                home.get("total_shots")
            ),

            "chutes_visitante": converter_numero(
                away.get("total_shots")
            ),

            "chutes_gol_mandante": converter_numero(
                home.get("shots_on_target")
            ),

            "chutes_gol_visitante": converter_numero(
                away.get("shots_on_target")
            ),

            "passes_mandante": converter_numero(
                home.get("passes")
            ),

            "passes_visitante": converter_numero(
                away.get("passes")
            ),

            "escanteios_mandante": converter_numero(
                home.get("corner_kicks")
            ),

            "escanteios_visitante": converter_numero(
                away.get("corner_kicks")
            ),

            "xg_mandante": converter_numero(
                home.get("xg", {}).get("actual")
            ),

            "xg_visitante": converter_numero(
                away.get("xg", {}).get("actual")
            ),

            "passes_certos_mandante": converter_numero(home.get("accurate_passes")),
            "passes_certos_visitante": converter_numero(away.get("accurate_passes")),
            "precisao_passes_api_mandante": converter_numero(home.get("pass_accuracy_pct")),
            "precisao_passes_api_visitante": converter_numero(away.get("pass_accuracy_pct")),
            "chutes_dentro_area_mandante": converter_numero(home.get("shots_inside_box")),
            "chutes_dentro_area_visitante": converter_numero(away.get("shots_inside_box")),
            "chutes_fora_area_mandante": converter_numero(home.get("shots_outside_box")),
            "chutes_fora_area_visitante": converter_numero(away.get("shots_outside_box")),
            "grandes_chances_mandante": converter_numero(home.get("big_chances")),
            "grandes_chances_visitante": converter_numero(away.get("big_chances")),
            "grandes_chances_marcadas_mandante": converter_numero(home.get("big_chances_scored")),
            "grandes_chances_marcadas_visitante": converter_numero(away.get("big_chances_scored")),
        }

    @staticmethod
    def player_records(stats, event, temporada=None):
        """Extrai estatisticas individuais disponiveis no shotmap da partida."""
        if not stats:
            return []

        positions = stats.get("average_positions", {})
        players = {}
        for lado in ("home", "away"):
            for player in positions.get(lado, []):
                player_id = player.get("player_id")
                if player_id is not None:
                    players[player_id] = {
                        "id_jogador": player_id,
                        "nome_jogador": player.get("name"),
                        "id_time": event["home_team_id"] if lado == "home" else event["away_team_id"],
                        "nome_time": event["home_team"] if lado == "home" else event["away_team"],
                        "titular_ou_participou": True,
                    }

        agregados = {}
        for shot in stats.get("shotmap", []):
            player_id = shot.get("player_id")
            if player_id is None:
                continue
            registro = agregados.setdefault(player_id, {"gols": 0, "chutes": 0, "chutes_no_alvo": 0, "xg": 0.0})
            registro["chutes"] += 1
            registro["xg"] += float(shot.get("xg") or 0)
            if shot.get("type") == "goal":
                registro["gols"] += 1
            if shot.get("type") in {"goal", "save", "post"}:
                registro["chutes_no_alvo"] += 1

        for player_id, valores in agregados.items():
            registro = players.setdefault(player_id, {
                "id_jogador": player_id,
                "nome_jogador": None,
                "id_time": None,
                "nome_time": None,
                "titular_ou_participou": True,
            })
            registro.update(valores)

        return [{
            "id_partida": stats["event_id"],
            "temporada": temporada if temporada is not None else event.get("season_id"),
            "id_jogador": registro["id_jogador"],
            "nome_jogador": registro["nome_jogador"],
            "id_time": registro["id_time"],
            "nome_time": registro["nome_time"],
            "jogou": registro["titular_ou_participou"],
            "gols": registro.get("gols", 0),
            "chutes": registro.get("chutes", 0),
            "chutes_no_alvo": registro.get("chutes_no_alvo", 0),
            "xg": registro.get("xg", 0),
        } for registro in players.values()]

    # =====================================================
    # Shot Map
    # =====================================================

    @staticmethod
    def get_shotmap(stats):

        return stats.get("shotmap", [])

    # =====================================================
    # Momentum
    # =====================================================

    @staticmethod
    def get_momentum(stats):

        return stats.get("momentum", [])

    # =====================================================
    # xG por minuto
    # =====================================================

    @staticmethod
    def get_xg_per_minute(stats):

        return stats.get("xg_per_minute", [])

    # =====================================================
    # Posições médias
    # =====================================================

    @staticmethod
    def get_average_positions(stats):

        return stats.get("average_positions", {})