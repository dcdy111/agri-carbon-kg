package com.carbon.v2.api.v1.service;

import java.util.Map;

/**
 * 与 {@code 区域农田二氧化碳排放量预测算子/feature_engineering.py} 中 FEATURE_NAMES 顺序、公式一致。
 */
public final class RegionalCo2FeatureBuilder {

    static final String[] FEATURE_NAMES = {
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
            "作物多样性"
    };

    private static final double EPS = 1e-8;

    private RegionalCo2FeatureBuilder() {
    }

    /**
     * @param body 与预测接口相同的中文键名
     */
    public static float[] buildFeatureVector(Map<String, Object> body) {
        double aTotal = num(body.get("农田农作物总播种面积_千公顷"));
        double aW = num(body.get("小麦播种面积_千公顷"));
        double aC = num(body.get("玉米播种面积_千公顷"));
        double aR = num(body.get("稻谷播种面积_千公顷"));
        double aS = num(body.get("大豆播种面积_千公顷"));
        double yW = num(body.get("小麦产量_万吨"));
        double yC = num(body.get("玉米产量_万吨"));
        double yS = num(body.get("大豆产量_万吨"));
        double yR = num(body.get("稻谷产量_万吨"));

        double sW = yW / (aW + EPS);
        double sC = yC / (aC + EPS);
        double sR = yR / (aR + EPS);
        double sS = yS / (aS + EPS);

        double totalSown = aTotal + aW + aC + aR + aS;
        double totalYield = yW + yC + yS + yR;
        int div = 0;
        if (aW > 0) {
            div++;
        }
        if (aC > 0) {
            div++;
        }
        if (aR > 0) {
            div++;
        }
        if (aS > 0) {
            div++;
        }

        return new float[]{
                (float) aTotal,
                (float) aW,
                (float) aC,
                (float) aR,
                (float) aS,
                (float) yW,
                (float) yC,
                (float) yS,
                (float) yR,
                (float) sW,
                (float) sC,
                (float) sR,
                (float) sS,
                (float) totalSown,
                (float) totalYield,
                (float) div
        };
    }

    private static double num(Object o) {
        if (o == null) {
            return 0;
        }
        if (o instanceof Number) {
            return ((Number) o).doubleValue();
        }
        String s = String.valueOf(o).trim();
        if (s.isEmpty()) {
            return 0;
        }
        try {
            return Double.parseDouble(s);
        } catch (Exception e) {
            return 0;
        }
    }
}
