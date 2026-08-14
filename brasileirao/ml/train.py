"""
==========================================
Treinamento dos Modelos
==========================================
"""

import joblib
import pandas as pd

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix
)

from ml.dataset import Dataset
from ml.models import Models


class Trainer:

    def __init__(self):

        self.dataset = Dataset()

        self.models = Models.get_models()

    # =====================================================
    # Carregar Dataset
    # =====================================================

    def load_dataset(self):

        treino, teste = self.dataset.split()

        features = self.dataset.get_features()

        x_train = treino[features].fillna(0)
        y_train = self.dataset.get_target(treino)

        x_test = teste[features].fillna(0)
        y_test = self.dataset.get_target(teste)

        return x_train, x_test, y_train, y_test

    # =====================================================
    # Treinar todos os modelos
    # =====================================================

    def train(self):

        x_train, x_test, y_train, y_test = self.load_dataset()

        resultados = []

        melhor_modelo = None
        melhor_nome = None
        melhor_score = 0

        print("=" * 60)
        print("TREINAMENTO")
        print("=" * 60)

        for nome, modelo in self.models.items():

            print(f"\nTreinando {nome}...")

            modelo.fit(x_train, y_train)

            pred = modelo.predict(x_test)

            acc = accuracy_score(y_test, pred)

            print(f"Acurácia: {acc:.4f}")

            print("\nClassification Report")

            print(
                classification_report(
                    y_test,
                    pred,
                    target_names=[
                        "Visitante",
                        "Empate",
                        "Mandante"
                    ]
                )
            )

            print("\nMatriz de Confusão")

            print(confusion_matrix(y_test, pred))

            resultados.append({

                "Modelo": nome,

                "Acuracia": acc

            })

            if acc > melhor_score:

                melhor_score = acc

                melhor_modelo = modelo

                melhor_nome = nome

        resultados = pd.DataFrame(resultados)

        print("\n")

        print("=" * 60)
        print("RESULTADOS")
        print("=" * 60)

        print(resultados)

        print("\nMelhor modelo:")

        print(melhor_nome)

        print(f"Acurácia: {melhor_score:.4f}")

        joblib.dump(

            melhor_modelo,

            "best_model.pkl"

        )

        print("\nModelo salvo em best_model.pkl")

        return melhor_modelo