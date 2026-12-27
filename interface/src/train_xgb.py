from pathlib import Path
import sys

import pandas as pd
from xgboost import XGBRegressor
from sklearn.model_selection import RandomizedSearchCV

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from src.ml_common import (
    CV, build_model, load_split, save_results
)


def main():
    split = load_split()
    X_train, _, y_train, _ = split

    estimator = XGBRegressor(
        objective="reg:squarederror",
        eval_metric="mae",
        tree_method="hist",
        random_state=42,
        n_jobs=1,
    )
    model = build_model(estimator)

    params = {
        "regressor__model__n_estimators": [300, 500, 700, 900],
        "regressor__model__max_depth": [3, 4, 5, 6, 8],
        "regressor__model__learning_rate": [0.02, 0.03, 0.05, 0.08, 0.1],
        "regressor__model__subsample": [0.7, 0.8, 0.9, 1.0],
        "regressor__model__colsample_bytree": [0.7, 0.8, 0.9, 1.0],
        "regressor__model__min_child_weight": [1, 3, 5],
        "regressor__model__reg_alpha": [0, 0.01, 0.1],
        "regressor__model__reg_lambda": [1, 2, 5, 10],
    }

    scoring = {
        "mae": "neg_mean_absolute_error",
        "rmse": "neg_root_mean_squared_error",
        "r2": "r2",
        "mape": "neg_mean_absolute_percentage_error",
    }

    search = RandomizedSearchCV(
        estimator=model,
        param_distributions=params,
        n_iter=35,
        scoring=scoring,
        refit="mae",
        cv=CV,
        random_state=42,
        n_jobs=-1,
        verbose=1,
        return_train_score=False,
    )
    search.fit(X_train, y_train)

    results_dir = ROOT / "results"
    results_dir.mkdir(exist_ok=True)
    cv_table = pd.DataFrame(search.cv_results_).sort_values("rank_test_mae")
    cv_table.to_csv(results_dir / "comparaison_xgb.csv", index=False)

    save_results(
        name="xgboost",
        filename="model_xgb.joblib",
        model=search.best_estimator_,
        split=split,
        params=search.best_params_,
        cv_mae=-search.best_score_,
    )


if __name__ == "__main__":
    main()
