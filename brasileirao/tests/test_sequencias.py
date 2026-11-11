import pandas as pd

from etl.sequencias import Sequencias


def test_calcular_resultados_com_strings_e_ints():
    df = pd.DataFrame(
        {
            "gols_mandante": ["2", "0", "1"],
            "gols_visitante": ["1", "0", "2"],
        }
    )

    result = Sequencias.calcular_resultados(df)

    assert result["gols_mandante"].tolist() == [2, 0, 1]
    assert result["gols_visitante"].tolist() == [1, 0, 2]
    assert result["resultado_mandante"].tolist() == ["V", "E", "D"]
    assert result["resultado_visitante"].tolist() == ["D", "E", "V"]
