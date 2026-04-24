package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.mapper.PortalVisualPayloadMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 全国碳排放大屏、西南碳汇大屏：JSON 存于 {@code portal_visual_payload}，首次访问时写入默认快照，之后只读库。
 */
@Service
public class PortalVisualService {

    private static final String KEY_CARBON_MAP = "carbon_map";
    private static final String KEY_CARBON_SINK = "carbon_sink";

    private static final List<String> REGIONS = List.of("重庆", "四川", "贵州", "云南", "西藏");

    private final PortalVisualPayloadMapper payloadMapper;
    private final ObjectMapper objectMapper;

    public PortalVisualService(PortalVisualPayloadMapper payloadMapper, ObjectMapper objectMapper) {
        this.payloadMapper = payloadMapper;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> carbonMapPayload() {
        return loadOrSeed(KEY_CARBON_MAP, this::buildDefaultCarbonMap);
    }

    public Map<String, Object> carbonSinkPayload() {
        return loadOrSeed(KEY_CARBON_SINK, this::buildDefaultCarbonSink);
    }

    private synchronized Map<String, Object> loadOrSeed(String key, java.util.function.Supplier<Map<String, Object>> defaults) {
        try {
            String json = payloadMapper.selectPayloadJson(key);
            if (json == null || json.isBlank()) {
                Map<String, Object> def = defaults.get();
                payloadMapper.insertPayload(key, objectMapper.writeValueAsString(def));
                json = payloadMapper.selectPayloadJson(key);
            }
            return objectMapper.readValue(json, new TypeReference<Map<String, Object>>() {
            });
        } catch (Exception e) {
            throw new IllegalStateException("读取门户可视化载荷失败: " + key, e);
        }
    }

    private Map<String, Object> buildDefaultCarbonMap() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("regions", REGIONS);
        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("totalEmission2019WanTon", 9982.96);
        summary.put("intensityKgPerHa", 21938.67);
        m.put("summary", summary);

        Map<String, Object> charts = new LinkedHashMap<>();
        charts.put("ecosystemEmission", List.of(148.69, 409.5, 148.81, 348.06, 15.33));
        charts.put("fertilizerEmission", List.of(81.57, 199.51, 74.6, 182.73, 4.32));
        charts.put("pesticideEmission", List.of(8.14, 22.84, 4.54, 23.39, 0.39));
        charts.put("emissionIntensityLine", List.of(444.41, 422.47, 271.48, 501.61, 564.62));
        charts.put("dieselPie", List.of(
                Map.of("name", "重庆", "value", 12.57),
                Map.of("name", "四川", "value", 27.86),
                Map.of("name", "贵州", "value", 6.7),
                Map.of("name", "云南", "value", 15.53),
                Map.of("name", "西藏", "value", 1.96)
        ));
        charts.put("filmPie", List.of(
                Map.of("name", "重庆", "value", 22.05),
                Map.of("name", "四川", "value", 63.84),
                Map.of("name", "贵州", "value", 22.85),
                Map.of("name", "云南", "value", 63.27),
                Map.of("name", "西藏", "value", 0.76)
        ));
        charts.put("machinePie", List.of(
                Map.of("name", "重庆", "value", 5.77),
                Map.of("name", "四川", "value", 16.73),
                Map.of("name", "贵州", "value", 9.48),
                Map.of("name", "云南", "value", 11.92),
                Map.of("name", "西藏", "value", 0.55)
        ));
        charts.put("nestedPieProvincialShare", List.of(
                Map.of("name", "重庆", "value", 18.59, "placeholder", 20.0),
                Map.of("name", "四川", "value", 78.72, "placeholder", 30.0),
                Map.of("name", "贵州", "value", 30.75, "placeholder", 35.0),
                Map.of("name", "云南", "value", 51.23, "placeholder", 40.0),
                Map.of("name", "西藏", "value", 7.35, "placeholder", 50.0)
        ));
        m.put("charts", charts);
        return m;
    }

    private Map<String, Object> buildDefaultCarbonSink() {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("regions", REGIONS);
        Map<String, Object> summary = new LinkedHashMap<>();
        summary.put("totalSinkWanTon", 15654.2);
        summary.put("chongqingSharePercent", 44.9);
        summary.put("sichuanSharePercent", 21.1);
        summary.put("guizhouSharePercent", 15.4);
        m.put("summary", summary);

        Map<String, Object> charts = new LinkedHashMap<>();
        charts.put("absorptionAndSink", Map.of(
                "absorption", List.of(2558.8, 7439.4, 2974.1, 3656.9, 95.2),
                "sink", List.of(2410.1, 7029.9, 2825.3, 3308.8, 79.8)
        ));
        charts.put("economicCoefficientLine", List.of(60.0, 45.0, 40.0, 40.0, 70.0, 34.0, 43.0, 25.0));
        charts.put("cropYieldStack", Map.of(
                "crops", List.of("蔬菜", "水稻", "小麦", "玉米", "薯类", "大豆", "花生", "油菜"),
                "chongqing", List.of(2008.76, 487.0, 6.91, 249.59, 283.64, 19.97, 13.68, 49.89),
                "sichuan", List.of(4639.13, 1469.82, 246.18, 1062.14, 543.23, 94.67, 68.37, 296.45),
                "guizhou", List.of(2734.84, 423.83, 32.98, 232.3, 302.87, 18.46, 11.62, 77.25),
                "yunnan", List.of(2304.14, 534.0, 71.9, 920.0, 168.3, 46.0, 6.76, 54.1),
                "xizang", List.of(77.49, 0.43, 19.19, 2.59, 0.19, 0.01, 0.02, 5.69)
        ));
        charts.put("emissionAbsorbIntensity", Map.of(
                "emissionIntensity", List.of(444.4, 422.4, 271.4, 501.6, 564.6),
                "absorbIntensity", List.of(7648.0, 7675.1, 5425.8, 5270.1, 3506.8)
        ));
        charts.put("absorbRateBar", List.of(45.0, 41.4, 48.5, 47.1, 42.3, 45.0, 45.0, 45.0));
        charts.put("absorbRateBg", List.of(99.5, 99.5, 99.5, 99.5, 99.5, 99.5, 99.5, 99.5));
        charts.put("sinkIntensityRose", List.of(
                Map.of("name", "重庆", "value", 7203.6),
                Map.of("name", "四川", "value", 7252.6),
                Map.of("name", "贵州", "value", 5154.3),
                Map.of("name", "云南", "value", 4768.5),
                Map.of("name", "西藏", "value", 2942.2)
        ));
        charts.put("sinkRoseTitle", "5132");
        m.put("charts", charts);

        List<List<Object>> bioTable = List.of(
                List.of("重庆", 3347.9, 1082.2, 17.3, 624.0, 405.2, 58.7, 31.8, 199.6),
                List.of("四川", 7731.9, 3266.3, 615.5, 2655.4, 776.0, 278.4, 159.0, 1185.8),
                List.of("贵州", 4558.1, 941.8, 82.5, 580.8, 432.6, 54.3, 27.0, 309.0),
                List.of("云南", 3840.2, 1186.6, 179.8, 2300.0, 240.4, 135.3, 15.7, 216.4),
                List.of("西藏", 129.1, 48.0, 10.0, 6.5, 0.3, 0.1, 0.1, 22.8)
        );
        m.put("bioYieldTable", Map.of(
                "columns", List.of("地区", "蔬菜", "水稻", "小麦", "玉米", "薯类", "大豆", "花生", "油菜"),
                "rows", bioTable
        ));
        return m;
    }
}
