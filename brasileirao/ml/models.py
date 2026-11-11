"""
==========================================
Modelos de Machine Learning
==========================================
"""

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder

from xgboost import XGBClassifier

from config import RANDOM_STATE


class Models:

    # =====================================================
    # Random Forest
    # =====================================================

    @staticmethod
    def random_forest():

        return RandomForestClassifier(

            n_estimators=500,

            max_depth=None,

            min_samples_split=2,

            min_samples_leaf=1,

            random_state=RANDOM_STATE,

            n_jobs=-1

        )

    # =====================================================
    # Regressão Logística
    # =====================================================

    @staticmethod
    def logistic():

        return Pipeline([

            ("preprocess", ColumnTransformer([
                ("numeric", StandardScaler(), lambda columns: [
                    column for column in columns
                    if column not in ["id_mandante", "id_visitante"]
                ]),
                ("teams", OneHotEncoder(handle_unknown="ignore"), [
                    "id_mandante",
                    "id_visitante"
                ])
            ])),

            ("model",

                LogisticRegression(

                    max_iter=5000,

                    random_state=RANDOM_STATE,

                    solver="lbfgs"

                )

            )

        ])

    # =====================================================
    # XGBoost
    # =====================================================

    @staticmethod
    def xgboost():

        return XGBClassifier(

            objective="multi:softprob",

            num_class=3,

            n_estimators=400,

            learning_rate=0.03,

            max_depth=5,

            subsample=0.8,

            colsample_bytree=0.8,

            random_state=RANDOM_STATE,

            eval_metric="mlogloss"

        )

    # =====================================================
    # Todos os modelos
    # =====================================================

    @staticmethod
    def get_models():

        return {

            "Random Forest": Models.random_forest(),

            "Logistic Regression": Models.logistic(),

            "XGBoost": Models.xgboost()

        }