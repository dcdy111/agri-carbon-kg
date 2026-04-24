import pandas as pd
import numpy as np
import joblib
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score
from catboost import CatBoostRegressor
import warnings

warnings.filterwarnings("ignore")


def load_data():
    try:
        train_df = pd.read_csv("train_data.csv", encoding="gbk")
        print("数据读取成功")
        return train_df
    except Exception as e:
        print("数据读取失败:", e)
        exit()


def create_features(df):
    area_cols = [c for c in df.columns if "播种面积" in c]
    yield_cols = [c for c in df.columns if "产量" in c]

    feats = pd.DataFrame()

    for c in area_cols + yield_cols:
        feats[c] = df[c]

    for ac in area_cols:
        crop = ac.replace("播种面积", "")
        yc = f"{crop}产量"
        if yc in df.columns:
            feats[f"{crop}_单产"] = df[yc] / (df[ac] + 1e-8)

    if area_cols:
        feats["总播种面积"] = df[area_cols].sum(axis=1)
    if yield_cols:
        feats["总产量"] = df[yield_cols].sum(axis=1)

    feats["作物多样性"] = (df[area_cols] > 0).sum(axis=1)

    feats = feats.replace([np.inf, -np.inf], np.nan)
    feats = feats.fillna(feats.median())

    return feats


def preprocess(train_df):
    target_col = "CO2总排放量（千克/亩）"
    y = train_df[target_col].values
    X_train = create_features(train_df)
    return X_train, y


def train_catboost_with_overfit_check(X_train, y_train):
    X_tr, X_val, y_tr, y_val = train_test_split(
        X_train, y_train, test_size=0.15, random_state=42
    )

    print("开始训练 CatBoost（初始参数）")

    model = CatBoostRegressor(
        iterations=1200,
        depth=8,
        learning_rate=0.03,
        subsample=0.8,
        l2_leaf_reg=3,
        loss_function="RMSE",
        verbose=False,
        random_seed=42
    )

    model.fit(X_tr, y_tr, eval_set=(X_val, y_val))

    train_r2 = r2_score(y_tr, model.predict(X_tr))
    val_r2 = r2_score(y_val, model.predict(X_val))
    gap = train_r2 - val_r2

    print(f"CatBoost 初始结果：")
    print(f"训练集 R² = {train_r2:.4f}")
    print(f"验证集 R² = {val_r2:.4f}")
    print(f"差值 gap = {gap:.4f}")

    if gap <= 0.10:
        print("无过拟合，模型良好")
        return model
    elif gap <= 0.25:
        print("轻微过拟合，可接受")
        return model
    else:
        print("检测到明显过拟合，正在自动优化模型参数")

        model2 = CatBoostRegressor(
            iterations=1500,
            depth=6,
            learning_rate=0.02,
            subsample=0.7,
            l2_leaf_reg=6,
            loss_function="RMSE",
            verbose=False,
            random_seed=42
        )
        model2.fit(X_tr, y_tr, eval_set=(X_val, y_val))

        train_r2_2 = r2_score(y_tr, model2.predict(X_tr))
        val_r2_2 = r2_score(y_val, model2.predict(X_val))
        gap2 = train_r2_2 - val_r2_2

        print("优化后 CatBoost：")
        print(f"训练集 R² = {train_r2_2:.4f}")
        print(f"验证集 R² = {val_r2_2:.4f}")
        print(f"gap = {gap2:.4f}")

        if gap2 < gap:
            print("优化成功，减少了过拟合")
            return model2
        else:
            print("优化后效果未改善，使用初始模型")
            return model


def main():
    print("区域农田碳排放预测模型训练")
    print("=" * 40)

    train_df = load_data()
    X_train, y_train = preprocess(train_df)
    model = train_catboost_with_overfit_check(X_train, y_train)

    joblib.dump(model, "catboost_model.pkl")
    print("模型已保存: catboost_model.pkl")
    print("训练完成")


if __name__ == "__main__":
    main()