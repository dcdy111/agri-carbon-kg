package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Optional;

@Service
public class PredictionService {

    private final RegionalCo2MlService regionalCo2MlService;

    public PredictionService(RegionalCo2MlService regionalCo2MlService) {
        this.regionalCo2MlService = regionalCo2MlService;
    }

    /**
     * 区域农田 CO₂：请求体键名为中文，与测算页 {@code regionPrediction} 一致。
     * 可选 {@code method}：{@code ml} / {@code catboost} 为 CatBoost；缺省或其它为经验线性公式（兼容旧前端）。
     */
    public Map<String, Object> predictCo2(Map<String, Object> body) {
        if (body == null) {
            return fail("请求体不能为空");
        }
        String mode = str(body.get("method"));
        if ("ml".equalsIgnoreCase(mode) || "catboost".equalsIgnoreCase(mode)) {
            return predictMl(body);
        }
        return predictEmpirical(body);
    }

    private Map<String, Object> predictMl(Map<String, Object> body) {
        if (!regionalCo2MlService.isModelReady()) {
            return fail("机器学习模型未加载，请将 model.cbm 置于 classpath:ml/regional-co2/ 并重启服务（可用算子目录 train_and_export_cbm.py 生成）");
        }
        String province = str(body.get("省"));
        String city = str(body.get("市"));
        String county = str(body.get("县"));
        if (province.isEmpty() || city.isEmpty()) {
            return fail("请填写省、市");
        }
        Optional<Double> intensity = regionalCo2MlService.predictIntensityKgPerMu(body);
        Optional<Double> totalTons = regionalCo2MlService.predictTotalCo2Tons(body);
        if (intensity.isEmpty() || totalTons.isEmpty()) {
            return fail("模型预测失败，请检查播种面积与产量等字段是否为有效数字");
        }
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("province", province);
        data.put("city", city);
        data.put("county", county);
        data.put("co2_emission", totalTons.get());
        data.put("co2_intensity_kg_per_mu", intensity.get());
        data.put("unit", "吨 CO₂（由千克/亩强度 × 总播种面积折算，见接口说明）");
        data.put("prediction_method", "ML_CATBOOST");

        Map<String, Object> resp = new LinkedHashMap<>();
        resp.put("success", true);
        resp.put("data", data);
        return resp;
    }

    /**
     * 原经验加权公式（非文献系数法），仅作兼容。
     */
    private Map<String, Object> predictEmpirical(Map<String, Object> body) {
        Map<String, Object> resp = new LinkedHashMap<>();
        try {
            String province = str(body.get("省"));
            String city = str(body.get("市"));
            String county = str(body.get("县"));
            if (province.isEmpty() || city.isEmpty()) {
                resp.put("success", false);
                resp.put("message", "请填写省、市");
                return resp;
            }

            double totalArea = num(body.get("农田农作物总播种面积_千公顷"));
            double wheat = num(body.get("小麦播种面积_千公顷"));
            double corn = num(body.get("玉米播种面积_千公顷"));
            double rice = num(body.get("稻谷播种面积_千公顷"));
            double soy = num(body.get("大豆播种面积_千公顷"));
            double wYield = num(body.get("小麦产量_万吨"));
            double cYield = num(body.get("玉米产量_万吨"));
            double soyYield = num(body.get("大豆产量_万吨"));
            double riceYield = num(body.get("稻谷产量_万吨"));

            double co2 = totalArea * 120 + wheat * 85 + corn * 90 + rice * 95 + soy * 70
                    + wYield * 2.1 + cYield * 2.0 + soyYield * 1.8 + riceYield * 2.2;
            if (!Double.isFinite(co2)) {
                resp.put("success", false);
                resp.put("message", "播种面积或产量须为有效数字");
                return resp;
            }

            Map<String, Object> data = new LinkedHashMap<>();
            data.put("province", province);
            data.put("city", city);
            data.put("county", county);
            data.put("co2_emission", co2);
            data.put("unit", "吨 CO₂ 当量（经验加权，兼容旧版）");
            data.put("prediction_method", "EMPIRICAL_LINEAR");

            resp.put("success", true);
            resp.put("data", data);
        } catch (Exception e) {
            resp.put("success", false);
            resp.put("message", "参数解析失败");
        }
        return resp;
    }

    private static Map<String, Object> fail(String message) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("success", false);
        m.put("message", message);
        return m;
    }

    private static String str(Object o) {
        if (o == null) {
            return "";
        }
        return String.valueOf(o).trim();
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
            return Double.NaN;
        }
    }
}
