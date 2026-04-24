# -*- coding: utf-8 -*-
"""与 Java RegionalCo2FeatureBuilder 列顺序必须完全一致。"""
import numpy as np
import pandas as pd

EPS = 1e-8

# 与 RegionalCo2FeatureBuilder.FEATURE_NAMES 一致
FEATURE_NAMES = [
    "农田农作物总播种面积_千公顷",
    "小麦播种面积_千公顷",
    "玉米播种面积_千公顷",
    "稻谷播种面积_千公顷",
    "大豆播种面积_千公顷",
    "小麦产量_万吨",
    "玉米产量_万吨",
    "大豆产量_万吨",
    "稻谷产量_万吨",
    "小麦单产",
    "玉米单产",
    "稻谷单产",
    "大豆单产",
    "总播种面积",
    "总产量",
    "作物多样性",
]


def _num(df, col):
    if col not in df.columns:
        return pd.Series(0.0, index=df.index)
    return pd.to_numeric(df[col], errors="coerce").fillna(0.0)


def create_features(df: pd.DataFrame) -> pd.DataFrame:
    a_total = _num(df, "农田农作物总播种面积_千公顷")
    a_w = _num(df, "小麦播种面积_千公顷")
    a_c = _num(df, "玉米播种面积_千公顷")
    a_r = _num(df, "稻谷播种面积_千公顷")
    a_s = _num(df, "大豆播种面积_千公顷")
    y_w = _num(df, "小麦产量_万吨")
    y_c = _num(df, "玉米产量_万吨")
    y_s = _num(df, "大豆产量_万吨")
    y_r = _num(df, "稻谷产量_万吨")

    s_w = y_w / (a_w + EPS)
    s_c = y_c / (a_c + EPS)
    s_r = y_r / (a_r + EPS)
    s_s = y_s / (a_s + EPS)

    total_sown = a_total + a_w + a_c + a_r + a_s
    total_yield = y_w + y_c + y_s + y_r
    diversity = (
        (a_w > 0).astype(int)
        + (a_c > 0).astype(int)
        + (a_r > 0).astype(int)
        + (a_s > 0).astype(int)
    )

    out = pd.DataFrame(
        {
            "农田农作物总播种面积_千公顷": a_total,
            "小麦播种面积_千公顷": a_w,
            "玉米播种面积_千公顷": a_c,
            "稻谷播种面积_千公顷": a_r,
            "大豆播种面积_千公顷": a_s,
            "小麦产量_万吨": y_w,
            "玉米产量_万吨": y_c,
            "大豆产量_万吨": y_s,
            "稻谷产量_万吨": y_r,
            "小麦单产": s_w,
            "玉米单产": s_c,
            "稻谷单产": s_r,
            "大豆单产": s_s,
            "总播种面积": total_sown,
            "总产量": total_yield,
            "作物多样性": diversity.astype(float),
        }
    )
    out = out.replace([np.inf, -np.inf], np.nan)
    out = out.fillna(out.median())
    return out[FEATURE_NAMES]
