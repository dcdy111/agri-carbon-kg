# -*- coding: utf-8 -*-
"""训练区域农田 CO2 强度模型并导出 CatBoost .cbm，供 Java 加载。"""
import os
import sys

import pandas as pd
from catboost import CatBoostRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

from feature_engineering import create_features, FEATURE_NAMES

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "data", "train_data.csv")
OUT_CBM = os.path.join(ROOT, "model.cbm")
# 同步复制到 backend resources（脚本运行后手动或下面 copy）
BACKEND_ML = os.path.join(ROOT, "..", "backend", "src", "main", "resources", "ml", "regional-co2")


def main():
    for enc in ("gbk", "utf-8-sig", "utf-8"):
        try:
            train_df = pd.read_csv(DATA, encoding=enc)
            if "CO2总排放量（千克/亩）" in train_df.columns or len(train_df.columns) > 5:
                break
        except UnicodeDecodeError:
            continue
    else:
        raise RuntimeError("cannot read train CSV")

    target_col = "CO2总排放量（千克/亩）"
    y = pd.to_numeric(train_df[target_col], errors="coerce").fillna(0.0).values
    X = create_features(train_df)

    assert list(X.columns) == FEATURE_NAMES

    X_tr, X_val, y_tr, y_val = train_test_split(
        X, y, test_size=0.15, random_state=42
    )

    model = CatBoostRegressor(
        iterations=800,
        depth=8,
        learning_rate=0.03,
        subsample=0.8,
        l2_leaf_reg=3,
        loss_function="RMSE",
        verbose=False,
        random_seed=42,
    )
    model.fit(X_tr, y_tr, eval_set=(X_val, y_val))

    print("train R2", r2_score(y_tr, model.predict(X_tr)))
    print("val R2", r2_score(y_val, model.predict(X_val)))

    model.save_model(OUT_CBM)
    print("saved", OUT_CBM)

    os.makedirs(BACKEND_ML, exist_ok=True)
    import shutil

    dst = os.path.join(BACKEND_ML, "model.cbm")
    shutil.copy2(OUT_CBM, dst)
    print("copied to", dst)


if __name__ == "__main__":
    main()
