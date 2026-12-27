from sklearn.linear_model import LinearRegression

from training.ml_common import build_model, load_split, save_results


def main():
    split = load_split()
    X_train, _, y_train, _ = split

    model = build_model(
        LinearRegression(),
        scale_numeric=True,
    )
    model.fit(X_train, y_train)

    save_results(
        name="linear_regression",
        filename="model_linear.joblib",
        model=model,
        split=split,
        params={"model": "LinearRegression", "target_transform": "log1p"},
    )


if __name__ == "__main__":
    main()
