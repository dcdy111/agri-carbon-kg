package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class CarbonTradePortalService {

    private static final Map<String, Double> FACTOR_PER_MU_YEAR = Map.of(
            "straw_return", 0.035,
            "reduced_fertilizer", 0.022,
            "conservation_tillage", 0.03,
            "water_management", 0.018
    );

    private static final Map<String, String> MEASURE_NAMES = Map.of(
            "straw_return", "秸秆还田",
            "reduced_fertilizer", "减量施肥",
            "conservation_tillage", "保护性耕作",
            "water_management", "节水灌溉优化"
    );

    private static final Map<String, List<Double>> SCENARIO_MULTIPLIERS = Map.of(
            "straw_return", List.of(0.82, 1.00, 1.18),
            "reduced_fertilizer", List.of(0.80, 1.00, 1.15),
            "conservation_tillage", List.of(0.84, 1.00, 1.20),
            "water_management", List.of(0.78, 1.00, 1.22)
    );

    public Map<String, Object> estimate(String measureType, double areaMu, int years, double carbonPrice) {
        int y = Math.max(1, years);
        double area = Math.max(0, areaMu);
        double price = Math.max(0, carbonPrice);
        double factor = FACTOR_PER_MU_YEAR.getOrDefault(measureType, 0.03);
        double totalCO2e = area * y * factor;
        double tradeable = totalCO2e * 0.9;
        double revenue = tradeable * price;
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("measureType", measureType);
        m.put("measureName", MEASURE_NAMES.getOrDefault(measureType, measureType));
        m.put("factorPerMuYear", factor);
        m.put("areaMu", area);
        m.put("years", y);
        m.put("carbonPrice", price);
        m.put("totalCO2e", totalCO2e);
        m.put("tradeable", tradeable);
        m.put("revenue", revenue);
        m.put("ruleType", "平台演示估算");
        m.put("tradeableRatio", 0.9d);
        m.put("methodologyStatus", "当前结果用于项目初筛，不等同于核证签发口径");
        m.put("scenarios", scenariosFor(measureType, area, y, price, factor));
        m.put("assumptions", List.of(
                "测算以面积、实施年限和平台演示系数为基础，适合项目初筛与比赛展示。",
                "可交易比例默认按 90% 估算，用于模拟核证后可转化的减排量/增汇量。",
                "实际项目收益受方法学适配、数据完整度、核证成本与成交价格影响。"
        ));
        return m;
    }

    private List<Map<String, Object>> scenariosFor(String measureType, double area, int years, double price, double baseFactor) {
        List<Double> multipliers = SCENARIO_MULTIPLIERS.getOrDefault(measureType, List.of(0.85, 1.00, 1.15));
        String[] keys = {"conservative", "neutral", "optimistic"};
        String[] labels = {"保守估算", "中性估算", "理想估算"};
        java.util.ArrayList<Map<String, Object>> scenarios = new java.util.ArrayList<>();
        for (int i = 0; i < Math.min(keys.length, multipliers.size()); i++) {
            double multiplier = multipliers.get(i);
            double totalCO2e = area * years * baseFactor * multiplier;
            double tradeable = totalCO2e * 0.9d;
            double revenue = tradeable * price;
            Map<String, Object> row = new LinkedHashMap<>();
            row.put("key", keys[i]);
            row.put("label", labels[i]);
            row.put("multiplier", multiplier);
            row.put("totalCO2e", totalCO2e);
            row.put("tradeable", tradeable);
            row.put("revenue", revenue);
            scenarios.add(row);
        }
        return scenarios;
    }
}
