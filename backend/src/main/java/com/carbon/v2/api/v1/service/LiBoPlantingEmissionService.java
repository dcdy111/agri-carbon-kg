package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * 李波等(2011) 种植业六源碳排放系数法，Et 单位 kg C。
 * 系数与 {@code V2/frontend} 原 liBo2011Coefficients 及综述一致。
 */
@Service
public class LiBoPlantingEmissionService {

    public static final double FERTILIZER = 0.8956;
    public static final double PESTICIDE = 4.9341;
    public static final double FILM = 5.18;
    public static final double DIESEL = 0.5927;
    public static final double SOWING_AREA = 16.47;
    public static final double IRRIGATION_AREA = 20.476;

    /**
     * @param body 字段：fertilizerKg, pesticideKg, filmKg, dieselKg, sowingAreaHa, irrigationAreaHa（均为数字或可解析字符串）
     */
    public Map<String, Object> computeCoefficientEmission(Map<String, Object> body) {
        Map<String, Object> resp = new LinkedHashMap<>();
        if (body == null) {
            resp.put("success", false);
            resp.put("message", "请求体不能为空");
            return resp;
        }
        try {
            double gF = num(body.get("fertilizerKg"));
            double gP = num(body.get("pesticideKg"));
            double ge = num(body.get("filmKg"));
            double gs = num(body.get("dieselKg"));
            double am = num(body.get("sowingAreaHa"));
            double gi = num(body.get("irrigationAreaHa"));

            double emissionKgC = gF * FERTILIZER + gP * PESTICIDE + ge * FILM + gs * DIESEL
                    + am * SOWING_AREA + gi * IRRIGATION_AREA;
            if (!Double.isFinite(emissionKgC)) {
                resp.put("success", false);
                resp.put("message", "参数须为有效数字");
                return resp;
            }
            resp.put("success", true);
            resp.put("method", "LI_BO_2011");
            resp.put("emissionKgC", emissionKgC);
            Map<String, Object> coeffs = new LinkedHashMap<>();
            coeffs.put("fertilizerKgCPerKg", FERTILIZER);
            coeffs.put("pesticideKgCPerKg", PESTICIDE);
            coeffs.put("filmKgCPerKg", FILM);
            coeffs.put("dieselKgCPerKg", DIESEL);
            coeffs.put("sowingAreaKgCPerHa", SOWING_AREA);
            coeffs.put("irrigationAreaKgCPerHa", IRRIGATION_AREA);
            resp.put("coefficients", coeffs);
        } catch (Exception e) {
            resp.put("success", false);
            resp.put("message", "参数解析失败");
        }
        return resp;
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
