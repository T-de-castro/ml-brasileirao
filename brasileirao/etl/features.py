"""
==========================================
Geração das Features para Machine Learning
==========================================
"""

import pandas as pd
from sqlalchemy import text
from sqlalchemy.dialects.postgresql import insert

from database.db import get_engine
from core.fixtures import deduplicate_fixture_records

from etl.medias import Medias
from etl.sequencias import Sequencias


class FeaturesGenerator:

    def __init__(self):

        self.engine = get_engine()

    # =====================================================
    # Carregar dados
    # =====================================================

    def load_data(self):

        query = """
            SELECT

                p.*,

                e.posse_mandante,
                e.posse_visitante,

                e.chutes_mandante,
                e.chutes_visitante,

                e.chutes_gol_mandante,
                e.chutes_gol_visitante,

                e.escanteios_mandante,
                e.escanteios_visitante,

                e.passes_mandante,
                e.passes_visitante,

                e.xg_mandante,
                e.xg_visitante,

                e.faltas_mandante,
                e.faltas_visitante,
                e.cartoes_amarelos_mandante,
                e.cartoes_amarelos_visitante,
                e.cartoes_vermelhos_mandante,
                e.cartoes_vermelhos_visitante,
                e.impedimentos_mandante,
                e.impedimentos_visitante,
                e.precisao_passes_mandante,
                e.precisao_passes_visitante

            FROM partidas p

            LEFT JOIN estatisticas_partida e

                ON p.id_partida = e.id_partida

            ORDER BY data
        """

        return deduplicate_fixture_records(
            pd.read_sql(query, self.engine),
            season_column="temporada",
            round_column="rodada",
            home_column="id_mandante",
            away_column="id_visitante",
            date_column="data",
            match_id_column="id_partida",
            home_goals_column="gols_mandante",
            away_goals_column="gols_visitante",
        )

    # =====================================================
    # Diferenças
    # =====================================================

    @staticmethod
    def calcular_diferencas(df):

        df["diff_ataque"] = (
            df["media_gols_mandante"]
            - df["media_gols_sofridos_visitante"]
        )

        df["diff_defesa"] = (
            df["media_gols_visitante"]
            - df["media_gols_sofridos_mandante"]
        )

        df["diff_posse"] = (
            df["media_posse_mandante"]
            - df["media_posse_visitante"]
        )

        df["diff_xg"] = (
            df["media_xg_mandante"]
            - df["media_xg_visitante"]
        )

        df["diff_chutes"] = (
            df["media_chutes_mandante"]
            - df["media_chutes_visitante"]
        )

        df["diff_chutes_gol"] = (
            df["media_chutes_gol_mandante"]
            - df["media_chutes_gol_visitante"]
        )

        df["diff_escanteios"] = (
            df["media_escanteios_mandante"]
            - df["media_escanteios_visitante"]
        )

        df["diff_passes"] = (
            df["media_passes_mandante"]
            - df["media_passes_visitante"]
        )

        df["diff_pontos"] = (
            df["media_pontos_mandante"]
            - df["media_pontos_visitante"]
        )

        for nome in [
            "faltas",
            "cartoes_amarelos",
            "cartoes_vermelhos",
            "impedimentos",
            "precisao_passes",
        ]:
            df[f"diff_{nome}"] = (
                df[f"media_{nome}_mandante"]
                - df[f"media_{nome}_visitante"]
            )

        return df

    @staticmethod
    def calcular_media_estatisticas(df):
        df = df.sort_values(["data", "id_partida"]).copy()
        for nome in [
            "faltas",
            "cartoes_amarelos",
            "cartoes_vermelhos",
            "impedimentos",
            "precisao_passes",
        ]:
            for lado, time in [("mandante", "id_mandante"), ("visitante", "id_visitante")]:
                df[f"media_{nome}_{lado}"] = (
                    df.groupby(time)[f"{nome}_{lado}"]
                    .transform(lambda valores: valores.shift().expanding().mean())
                )
        return df

    @staticmethod
    def calcular_forma_geral(df):

        df = df.sort_values(["data", "id_partida"]).copy()
        historico = {}
        colunas = [
            "jogos_anteriores_mandante",
            "jogos_anteriores_visitante",
            "media_forma_gols_mandante",
            "media_forma_gols_visitante",
            "media_forma_sofridos_mandante",
            "media_forma_sofridos_visitante",
            "media_forma_pontos_mandante",
            "media_forma_pontos_visitante",
            "media_forma_pontos_ultimos5_mandante",
            "media_forma_pontos_ultimos5_visitante",
            "taxa_vitorias_mandante",
            "taxa_vitorias_visitante",
            "dias_descanso_mandante",
            "dias_descanso_visitante",
        ]
        for coluna in colunas:
            df[coluna] = 0.0

        for indice, partida in df.iterrows():
            data = pd.Timestamp(partida["data"])
            times = [
                ("mandante", partida["id_mandante"], partida["gols_mandante"], partida["gols_visitante"], partida["pontos_mandante"]),
                ("visitante", partida["id_visitante"], partida["gols_visitante"], partida["gols_mandante"], partida["pontos_visitante"]),
            ]

            for lado, time, gols, sofridos, pontos in times:
                dados = historico.get(time, {"gols": [], "sofridos": [], "pontos": [], "vitorias": 0, "ultima_data": None})
                prefixo = f"_{lado}"
                df.loc[indice, f"jogos_anteriores{prefixo}"] = len(dados["gols"])
                if dados["gols"]:
                    df.loc[indice, f"media_forma_gols{prefixo}"] = sum(dados["gols"]) / len(dados["gols"])
                    df.loc[indice, f"media_forma_sofridos{prefixo}"] = sum(dados["sofridos"]) / len(dados["sofridos"])
                    df.loc[indice, f"media_forma_pontos{prefixo}"] = sum(dados["pontos"]) / len(dados["pontos"])
                    df.loc[indice, f"media_forma_pontos_ultimos5{prefixo}"] = sum(dados["pontos"][-5:]) / min(5, len(dados["pontos"]))
                    df.loc[indice, f"taxa_vitorias{prefixo}"] = dados["vitorias"] / len(dados["gols"])
                    if dados["ultima_data"] is not None:
                        df.loc[indice, f"dias_descanso{prefixo}"] = max(0, (data - dados["ultima_data"]).days)

                if pd.notna(gols) and pd.notna(sofridos):
                    resultado = "V" if gols > sofridos else "E" if gols == sofridos else "D"
                    dados["gols"].append(gols)
                    dados["sofridos"].append(sofridos)
                    dados["pontos"].append(pontos)
                    dados["vitorias"] += resultado == "V"
                    dados["ultima_data"] = data
                historico[time] = dados

        return df

    # =====================================================
    # Gerar Features
    # =====================================================

    def generate(self, as_of_season=None, before_round=None):

        print("Carregando partidas...")

        df = self.load_data()

        if as_of_season is not None and before_round is not None:
            partidas_sem_resultado = (
                (df["temporada"] == as_of_season)
                & (df["rodada"] >= before_round)
            )
            estatisticas = [
                "posse_mandante", "posse_visitante",
                "chutes_mandante", "chutes_visitante",
                "chutes_gol_mandante", "chutes_gol_visitante",
                "escanteios_mandante", "escanteios_visitante",
                "passes_mandante", "passes_visitante",
                "xg_mandante", "xg_visitante",
                "faltas_mandante", "faltas_visitante",
                "cartoes_amarelos_mandante", "cartoes_amarelos_visitante",
                "cartoes_vermelhos_mandante", "cartoes_vermelhos_visitante",
                "impedimentos_mandante", "impedimentos_visitante",
                "precisao_passes_mandante", "precisao_passes_visitante",
            ]
            colunas_ocultas = [
                "gols_mandante", "gols_visitante", *estatisticas
            ]
            df.loc[partidas_sem_resultado, colunas_ocultas] = None

        print("Calculando resultados...")

        df = Sequencias.calcular_resultados(df)

        print("Calculando pontos...")

        df = Sequencias.calcular_pontos(df)
        df = Sequencias.calcular_vitorias(df)

        print("Calculando médias...")

        df = Medias.calcular_media_gols(df)
        df = Medias.calcular_media5(df)
        df = Medias.calcular_media_posse(df)
        df = Medias.calcular_media_xg(df)
        df = Medias.calcular_media_chutes(df)
        df = Medias.calcular_media_escanteios(df)
        df = Medias.calcular_media_passes(df)
        df = self.calcular_media_estatisticas(df)

        print("Calculando sequências...")

        df = Sequencias.calcular_pontos_acumulados(df)
        df = Sequencias.calcular_media_pontos(df)
        df = Sequencias.calcular_sequencias(df)
        df = Sequencias.calcular_tendencias(df)
        df = Sequencias.calcular_head_to_head(df)

        print("Calculando diferenças...")

        df = self.calcular_diferencas(df)

        print("Calculando forma geral...")

        df = self.calcular_forma_geral(df)

        return df

    # =====================================================
    # Salvar Features
    # =====================================================

    def save(self, df):

        colunas = [

            "id_partida",
            "id_mandante",
            "id_visitante",
            "rodada",

            "media_gols_mandante",
            "media_gols_visitante",

            "media_gols_sofridos_mandante",
            "media_gols_sofridos_visitante",

            "media5_gols_mandante",
            "media5_gols_visitante",

            "media5_gols_sofridos_mandante",
            "media5_gols_sofridos_visitante",

            "media_posse_mandante",
            "media_posse_visitante",

            "media_xg_mandante",
            "media_xg_visitante",

            "media_chutes_mandante",
            "media_chutes_visitante",

            "media_chutes_gol_mandante",
            "media_chutes_gol_visitante",

            "media_escanteios_mandante",
            "media_escanteios_visitante",

            "media_passes_mandante",
            "media_passes_visitante",

            "media_faltas_mandante",
            "media_faltas_visitante",
            "media_cartoes_amarelos_mandante",
            "media_cartoes_amarelos_visitante",
            "media_cartoes_vermelhos_mandante",
            "media_cartoes_vermelhos_visitante",
            "media_impedimentos_mandante",
            "media_impedimentos_visitante",
            "media_precisao_passes_mandante",
            "media_precisao_passes_visitante",

            "media_pontos_mandante",
            "media_pontos_visitante",

            "seq_sem_derrota_mandante",
            "seq_sem_derrota_visitante",

            "seq_vitorias_mandante",
            "seq_vitorias_visitante",

            "vitorias_mandante",
            "vitorias_visitante",

            "tendencia_pontos_mandante",
            "tendencia_pontos_visitante",

            "h2h_vitorias_mandante",
            "h2h_empates",
            "h2h_vitorias_visitante",

            "diff_ataque",
            "diff_defesa",
            "diff_posse",
            "diff_xg",
            "diff_chutes",
            "diff_chutes_gol",
            "diff_escanteios",
            "diff_passes",
            "diff_pontos",
            "diff_faltas",
            "diff_cartoes_amarelos",
            "diff_cartoes_vermelhos",
            "diff_impedimentos",
            "diff_precisao_passes"

            ,"jogos_anteriores_mandante"
            ,"jogos_anteriores_visitante"
            ,"media_forma_gols_mandante"
            ,"media_forma_gols_visitante"
            ,"media_forma_sofridos_mandante"
            ,"media_forma_sofridos_visitante"
            ,"media_forma_pontos_mandante"
            ,"media_forma_pontos_visitante"
            ,"media_forma_pontos_ultimos5_mandante"
            ,"media_forma_pontos_ultimos5_visitante"
            ,"taxa_vitorias_mandante"
            ,"taxa_vitorias_visitante"
            ,"dias_descanso_mandante"
            ,"dias_descanso_visitante"

        ]

        dados = df[colunas].copy()
        dados = dados.replace({pd.NA: None}).where(pd.notna(dados), None)

        with self.engine.begin() as conn:
            for coluna in colunas:
                if coluna == "id_partida":
                    continue
                conn.execute(
                    text(f'ALTER TABLE features ADD COLUMN IF NOT EXISTS "{coluna}" DOUBLE PRECISION')
                )
            conn.execute(
                text(
                    "CREATE UNIQUE INDEX IF NOT EXISTS "
                    "idx_features_id_partida_unique ON features (id_partida)"
                )
            )

        dados.to_sql(
            "features",
            self.engine,
            if_exists="append",
            index=False,
            chunksize=10,
            method=self._upsert_features,
        )

        print("Tabela FEATURES atualizada.")

    @staticmethod
    def _upsert_features(table, conn, keys, data_iter):
        for row in data_iter:
            values = dict(zip(keys, row))
            stmt = insert(table.table).values(values)
            stmt = stmt.on_conflict_do_update(
                index_elements=["id_partida"],
                set_={
                    column: getattr(stmt.excluded, column)
                    for column in keys
                    if column != "id_partida"
                },
            )
            conn.execute(stmt)