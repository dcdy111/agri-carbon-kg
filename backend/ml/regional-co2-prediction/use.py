import pandas as pd
import numpy as np
import joblib


def load_test_data():
    try:
        test_df = pd.read_csv("test_data.csv", encoding="gbk")
        print("测试数据读取成功")
        return test_df
    except Exception as e:
        print("测试数据读取失败:", e)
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


def load_model():
    try:
        model = joblib.load("catboost_model.pkl")
        print("模型加载成功")
        return model
    except Exception as e:
        print("模型加载失败:", e)
        exit()


def main():
    print("区域农田碳排放预测")
    print("=" * 30)

    model = load_model()
    test_df = load_test_data()

    X_test = create_features(test_df)

    predictions = model.predict(X_test)

    result_df = pd.DataFrame({
        "省": test_df["省"],
        "市": test_df["市"],
        "县": test_df["县"],
        "CO2排放量预测（千克/亩）": predictions
    })

    result_df.to_csv("results.csv", index=False, encoding="utf-8-sig")

    print(f"预测完成，共预测 {len(predictions)} 条数据")
    print("结果已保存至: prediction_results.csv")

    print("\n预测结果预览:")
    print(result_df.head())


if __name__ == "__main__":
    main()