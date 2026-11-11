"""
==========================================
Sistema Futebol ML
Interface Streamlit
==========================================
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st

from config import CURRENT_SEASON, ML_ENV

from etl.processor import ETLProcessor
from etl.features import FeaturesGenerator
from etl.spreadsheet import SpreadsheetImporter
from etl.statistics_csv import StatisticsCsvImporter

from ml.predict import Predictor
from ml.train import train_models
from ml.metrics import PredictionMetrics
from ml.backtest import (
    atualizar_previsoes_futuras,
    executar_backfill_historico_unico,
)

from database.dw import atualizar_dw


st.set_page_config(
    page_title="Futebol ML",
    page_icon="⚽",
    layout="wide"
)

st.title("⚽ Futebol ML")

st.write("Sistema de sincronização, treinamento e atualização do Data Warehouse.")


# ============================================
# Temporada
# ============================================

temporada = st.number_input(
    "Temporada",
    min_value=2018,
    max_value=2035,
    value=CURRENT_SEASON
)


season_ids = {
    2026: 28,
    2025: 29,
    2024: 30,
    2023: 31,
    2022: 32,
    2021: 33,
    2020: 212,
    2019: 34,
    2018: 35,
}

season_id = season_ids.get(temporada)


col1, col2 = st.columns(2)
col3, col4 = st.columns(2)


# ============================================
# API / IMPORTAÇÃO
# ============================================

with col1:

    if st.button(
        "📥 Importar planilhas",
        use_container_width=True
    ):

        with st.spinner("Importando partidas e estatísticas..."):

            total = SpreadsheetImporter().import_all()

            total_estatisticas = (
                StatisticsCsvImporter().import_all()
            )

            generator = FeaturesGenerator()

            generator.save(
                generator.generate()
            )

        st.success(
            f"{total['total']} partidas verificadas: "
            f"{total['novas']} novas e "
            f"{total['existentes']} já existentes. "
            f"{total_estatisticas} estatísticas sincronizadas."
        )


    if st.button(
        "🔄 Sincronizar API",
        use_container_width=True
    ):

        with st.spinner("Sincronizando API..."):

            processor = ETLProcessor()

            if season_id is None:

                st.error(
                    "Não há season_id configurado para esta temporada."
                )

                st.stop()

            resultado = processor.sync_season(
                season_id,
                temporada=int(temporada)
            )

            generator = FeaturesGenerator()

            generator.save(
                generator.generate()
            )

            if ML_ENV == "production":

                metrica = atualizar_previsoes_futuras(int(temporada))

            else:

                metrica = None


        mensagem = (
            f"Sincronização concluída: "
            f"{resultado['partidas']} partidas novas processadas, "
            f"{resultado['incompletas']} partidas existentes com placar "
            f"incompleto sincronizadas, "
            f"{resultado['existentes']} já existentes ignoradas, "
            f"{resultado['estatisticas']} estatísticas atualizadas."
        )

        if metrica:

            mensagem += (
                f" Assertividade acumulada: "
                f"{metrica['assertividade_resultado']:.2%} "
                f"até a rodada {metrica['rodada_ate']}."
            )

        st.success(mensagem)


# ============================================
# FEATURES
# ============================================

with col2:

    if st.button(
        "🧮 Gerar Features",
        use_container_width=True
    ):

        with st.spinner("Calculando Features..."):

            generator = FeaturesGenerator()

            df = generator.generate()

            generator.save(df)

        st.success("Features atualizadas.")


# ============================================
# IA
# ============================================

with col3:

    if st.button(
        "🧠 Treinar Modelo",
        use_container_width=True
    ):

        with st.spinner("Treinando IA..."):

            generator = FeaturesGenerator()

            features = generator.generate()

            generator.save(features)

            resultado = train_models()


        if resultado["comparacao"] is not None:
            vencedor = resultado["comparacao"].iloc[0]
            acuracia = (
                f"validação walk-forward: "
                f"{vencedor['assertividade_media']:.2%} "
                f"nas temporadas completas"
            )
        else:
            acuracia = (
                f"{resultado['acuracia']:.2%}"
                if resultado["acuracia"] is not None
                else "sem teste separado"
            )


        mae = (

            f"MAE gols: "
            f"{resultado['mae_mandante']:.2f}/"
            f"{resultado['mae_visitante']:.2f}"

            if resultado["mae_mandante"] is not None

            else
            "MAE disponível após resultados avaliáveis"
        )


        janela = (
            f"Janela desde {resultado['inicio_treino']}. "
            if resultado["inicio_treino"] is not None
            else ""
        )
        st.success(
            f"Treinamento concluído: {resultado['modelo']} com {acuracia}. "
            f"{janela}{mae}."
        )

        if resultado["comparacao"] is not None:
            comparacao = resultado["comparacao"]
            colunas = [
                "inicio_treino",
                "modelo",
                "temporadas_completas",
                "baseline_media",
                "baseline_balanceada_media",
                "assertividade_media",
                "assertividade_balanceada_media",
            ] + [
                coluna for coluna in comparacao.columns
                if (
                    coluna.startswith("assertividade_")
                    and coluna not in {
                        "assertividade_media",
                        "assertividade_balanceada_media",
                    }
                )
            ]
            tabela = comparacao[colunas].copy()
            colunas_percentuais = [
                coluna for coluna in tabela.columns
                if coluna == "baseline_media"
                or coluna == "baseline_balanceada_media"
                or coluna.startswith("assertividade_")
            ]
            tabela[colunas_percentuais] = tabela[colunas_percentuais] * 100
            st.dataframe(tabela, hide_index=True, use_container_width=True)
            if (
                vencedor["assertividade_media"]
                - vencedor["baseline_media"]
                < 0.01
            ):
                st.warning(
                    "O melhor modelo ficou a menos de 1 ponto percentual do "
                    "baseline simples; essa diferença ainda não demonstra uma "
                    "vantagem consistente."
                )
            st.caption(
                "A média usada para escolher o modelo considera apenas temporadas "
                "completas anteriores; a temporada em andamento aparece na tabela, "
                "mas não influencia a escolha. Relatório detalhado: "
                "models/training_window_comparison.csv."
            )


# ============================================
# PREVISÕES
# ============================================

with col4:

    if st.button(
        "📈 Atualizar Previsões",
        use_container_width=True
    ):

        with st.spinner("Gerando previsões..."):

            if ML_ENV == "production":

                generator = FeaturesGenerator()
                generator.save(generator.generate())
                metrica = atualizar_previsoes_futuras(CURRENT_SEASON)
            else:
                predictor = Predictor()
                predictor.predict(include_completed=False)
                metrica = PredictionMetrics().evaluate(
                    2025,
                    ML_ENV,
                    predictor.model_name,
                )


        if metrica:

            st.success(
                f"Previsões atualizadas. "
                f"Assertividade: "
                f"{metrica['assertividade_resultado']:.2%} "
                f"em {metrica['partidas_avaliadas']} partidas."
            )

        else:

            st.success(
                "Previsões atualizadas. "
                "Ainda não há partidas concluídas "
                "com previsões para calcular a assertividade."
            )

    if ML_ENV == "production" and st.button(
        "🗓️ Gerar histórico de previsões uma vez",
        use_container_width=True,
    ):
        with st.spinner("Gerando previsões históricas e atualizando o DW..."):
            resultado_historico = executar_backfill_historico_unico(
                CURRENT_SEASON
            )
            resultado_dw = atualizar_dw()

        if resultado_dw["status"] == "sucesso":
            if resultado_historico["executou_agora"]:
                st.success(
                    f"Histórico gerado: "
                    f"{resultado_historico['previsoes_geradas']} previsões. "
                    "Carga do DW concluída."
                )
            else:
                st.info(
                    "O backfill desta temporada já foi executado "
                    "(ou está em andamento). O DW foi atualizado."
                )
        else:
            st.error(
                "As previsões foram processadas, mas a carga do DW falhou: "
                f"{resultado_dw.get('mensagem')}"
            )


# ============================================
# DATA WAREHOUSE
# ============================================

st.divider()

st.subheader("🏢 Data Warehouse")

st.write(
    "Atualize o Data Warehouse com os dados "
    "mais recentes do banco operacional."
)


if st.button(
    "🔄 Atualizar dados no DW",
    type="primary",
    use_container_width=True
):

    with st.spinner(
        "Atualizando Data Warehouse..."
    ):

        try:

            resultado_dw = atualizar_dw()


            if resultado_dw["status"] == "sucesso":

                st.success(
                    "✅ Data Warehouse atualizado com sucesso!"
                )


                if resultado_dw.get("mensagem"):

                    st.info(
                        resultado_dw["mensagem"]
                    )


            else:

                st.error(
                    "❌ A atualização do DW não foi concluída."
                )


                if resultado_dw.get("mensagem"):

                    st.error(
                        resultado_dw["mensagem"]
                    )


        except Exception as e:

            st.error(
                f"❌ Erro ao atualizar o Data Warehouse: {e}"
            )


# ============================================
# MÉTRICAS PARA O BI
# ============================================

st.divider()

st.subheader("📊 Métricas para o BI")


metricas = PredictionMetrics().evaluate(
    CURRENT_SEASON
    if ML_ENV == "production"
    else 2025,

    ML_ENV
)


if metricas:

    st.metric(
        "Assertividade V/E/D",
        f"{metricas['assertividade_resultado']:.2%}"
    )

    st.caption(
        f"Temporada {metricas['temporada']} "
        f"até a rodada {metricas['rodada_ate']}; "
        f"{metricas['partidas_avaliadas']} partidas avaliadas."
    )

else:

    st.info(
        "A assertividade aparecerá após existirem "
        "previsões e resultados concluídos."
    )