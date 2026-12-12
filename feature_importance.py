import os

import lightgbm
import pandas


def main():
    for file_name in os.listdir(os.path.join(os.getcwd(), "models")):
        if file_name.endswith(".txt"):
            model = lightgbm.Booster(model_file=os.path.join(os.getcwd(), "models", file_name))
            dataframe = pandas.DataFrame(
                {
                    "feature": model.feature_name(),
                    "gain": model.feature_importance(importance_type="gain"),
                    "split": model.feature_importance(importance_type="split"),
                }
            )
            dataframe["gain_percent"] = dataframe["gain"] / dataframe["gain"].sum() * 100
            dataframe = dataframe[["feature", "gain_percent", "gain", "split"]]
            dataframe = dataframe.sort_values("gain_percent", ascending=False)
            dataframe["gain_percent"] = dataframe["gain_percent"].map(lambda x: f"{x:.4f}%")
            dataframe.to_csv(
                os.path.join(os.getcwd(), "temp", f"feature_importance_{os.path.splitext(file_name)[0]}.tsv"),
                index=False,
                header=False,
                encoding="utf-8-sig",
                sep="\t",
            )


if __name__ == "__main__":
    main()
