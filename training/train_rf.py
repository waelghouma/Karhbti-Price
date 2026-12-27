from pathlib import Path
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import RandomizedSearchCV

from training.ml_common import (
    CV, build_model, load_split, save_results
)


def main():
    split = load_split()
    X_train, _, y_train, _ = split

    estimator = RandomForestRegressor(random_state=42)
    model = build_model(estimator)

    params = {
        "regressor__model__n_estimators": [200, 400, 600],
        "regressor__model__max_depth": [30, None],
        "regressor__model__min_samples_leaf": [1, 2],
        "regressor__model__min_samples_split": [2, 4, 8],
        "regressor__model__max_features": [0.2, 0.3, 0.4, 0.5],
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
        n_iter=40,
        scoring=scoring,
        refit="mae",
        cv=CV,
        random_state=42,
        n_jobs=-1,
        verbose=1,
        return_train_score=False,
    )
    search.fit(X_train, y_train)

    results_dir = Path(__file__).resolve().parents[1] / "results"
    results_dir.mkdir(exist_ok=True)
    cv_table = pd.DataFrame(search.cv_results_).sort_values("rank_test_mae")
    cv_table.to_csv(results_dir / "comparaison_rf.csv", index=False)

    save_results(
        name="random_forest",
        filename="model_rf.joblib",
        model=search.best_estimator_,
        split=split,
        params=search.best_params_,
        cv_mae=-search.best_score_,
    )


if __name__ == "__main__":
    main()