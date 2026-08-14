import sys
from pathlib import Path

# Adiciona a raiz do projeto ao PYTHONPATH
sys.path.append(str(Path(__file__).resolve().parent.parent))

import json
import pandas as pd
import streamlit as st

from api.events import EventsService
from api.stats import StatsService

st.set_page_config(page_title="Explorar API", layout="wide")

events = EventsService()
stats = StatsService()

st.title("🔎 Explorador da API BSD")

st.write(
    "Escolha um evento e visualize exatamente tudo que a API retorna."
)

event_id = st.number_input(
    "ID do Evento",
    min_value=1,
    value=6993,
    step=1
)

col1, col2 = st.columns(2)

with col1:

    if st.button("Buscar Detalhes"):

        dados = events.get_event(event_id)

        st.subheader("JSON")

        st.json(dados)

        linhas = []

        def percorrer(prefixo, valor):

            if isinstance(valor, dict):

                for chave, v in valor.items():

                    percorrer(
                        f"{prefixo}.{chave}" if prefixo else chave,
                        v
                    )

            elif isinstance(valor, list):

                if len(valor) == 0:

                    linhas.append(
                        {
                            "Campo": prefixo,
                            "Valor": "[]"
                        }
                    )

                else:

                    for i, item in enumerate(valor):

                        percorrer(
                            f"{prefixo}[{i}]",
                            item
                        )

            else:

                linhas.append(
                    {
                        "Campo": prefixo,
                        "Valor": valor
                    }
                )

        percorrer("", dados)

        df = pd.DataFrame(linhas)

        st.subheader("Campos")

        st.dataframe(
            df,
            use_container_width=True,
            height=700
        )

with col2:

    if st.button("Buscar Estatísticas"):

        dados = stats.get_stats(event_id)

        st.subheader("JSON")

        st.json(dados)

        linhas = []

        def percorrer(prefixo, valor):

            if isinstance(valor, dict):

                for chave, v in valor.items():

                    percorrer(
                        f"{prefixo}.{chave}" if prefixo else chave,
                        v
                    )

            elif isinstance(valor, list):

                if len(valor) == 0:

                    linhas.append(
                        {
                            "Campo": prefixo,
                            "Valor": "[]"
                        }
                    )

                else:

                    for i, item in enumerate(valor):

                        percorrer(
                            f"{prefixo}[{i}]",
                            item
                        )

            else:

                linhas.append(
                    {
                        "Campo": prefixo,
                        "Valor": valor
                    }
                )

        percorrer("", dados)

        df = pd.DataFrame(linhas)

        st.subheader("Campos")

        st.dataframe(
            df,
            use_container_width=True,
            height=700
        )