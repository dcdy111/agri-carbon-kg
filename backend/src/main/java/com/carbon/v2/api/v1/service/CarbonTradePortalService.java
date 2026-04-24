package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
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
        m.put("totalCO2e", totalCO2e);
        m.put("tradeable", tradeable);
        m.put("revenue", revenue);
        return m;
    }
}
