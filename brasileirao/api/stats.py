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
            )
        }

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