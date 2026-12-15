"""
==========================================
Atualização do Data Warehouse
==========================================
"""

from sqlalchemy import text
from sqlalchemy.engine import URL

from config import DB_HOST, DB_PORT, DB_NAME, DB_USER, DB_PASSWORD
from database.db import get_dw_engine


def atualizar_dw():

    engine = get_dw_engine()

    try:

        with engine.begin() as conn:
            connection_string = URL.create(
                "postgresql",
                username=DB_USER,
                password=DB_PASSWORD,
                host=DB_HOST,
                port=DB_PORT,
                database=DB_NAME,
            ).render_as_string(hide_password=False)
            conn.execute(text("""
                ALTER TABLE fato_previsao
                    ADD COLUMN IF NOT EXISTS previsao_extra_trees VARCHAR(20),
                    ADD COLUMN IF NOT EXISTS previsao_regressao_logistica VARCHAR(20),
                    ADD COLUMN IF NOT EXISTS previsao_xgboost VARCHAR(20),
                    ADD COLUMN IF NOT EXISTS previsao_arvore_decisao VARCHAR(20),
                    ADD COLUMN IF NOT EXISTS previsao_floresta_aleatoria VARCHAR(20),
                    ADD COLUMN IF NOT EXISTS previsao_poisson VARCHAR(20)
            """))
            conn.execute(
                text("CALL sp_atualizar_dw(:connection_string)"),
                {"connection_string": connection_string},
            )
            conn.execute(text("""
                UPDATE fato_previsao destino
                SET previsao_extra_trees = origem.previsao_extra_trees,
                    previsao_regressao_logistica = origem.previsao_regressao_logistica,
                    previsao_xgboost = origem.previsao_xgboost,
                    previsao_arvore_decisao = origem.previsao_arvore_decisao,
                    previsao_floresta_aleatoria = origem.previsao_floresta_aleatoria,
                    previsao_poisson = origem.previsao_poisson
                FROM dblink(
                    :connection_string,
                    'SELECT id_previsao, previsao_extra_trees, '
                    'previsao_regressao_logistica, previsao_xgboost, '
                    'previsao_arvore_decisao, previsao_floresta_aleatoria, '
                    'previsao_poisson '
                    'FROM previsoes'
                ) AS origem(
                    id_previsao INTEGER,
                    previsao_extra_trees VARCHAR(20),
                    previsao_regressao_logistica VARCHAR(20),
                    previsao_xgboost VARCHAR(20),
                    previsao_arvore_decisao VARCHAR(20),
                    previsao_floresta_aleatoria VARCHAR(20),
                    previsao_poisson VARCHAR(20)
                )
                WHERE destino.id_previsao = origem.id_previsao
            """), {"connection_string": connection_string})

        mensagem = None

        try:

            with engine.connect() as conn:

                resultado = conn.execute(
                    text("""
                        SELECT mensagem
                        FROM log_carga_dw
                        ORDER BY id_carga DESC
                        LIMIT 1
                    """)
                ).fetchone()

                if resultado:

                    mensagem = resultado[0]

        except Exception:

            pass


        return {
            "status": "sucesso",
            "mensagem": mensagem
        }


    except Exception as e:

        return {
            "status": "erro",
            "mensagem": str(e)
        }