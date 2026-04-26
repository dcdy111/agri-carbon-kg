package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.mapper.PortalVisualPayloadMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 全国碳排放大屏、西南碳汇大屏：JSON 存于 {@code portal_visual_payload}。
 * 当类路径下资源版本更新时，会自动回写数据库，确保前端拿到最新资料包数据。
 */
@Service
public class PortalVisualService {

    private static final String KEY_CARBON_MAP = "carbon_map";
    private static final String KEY_CARBON_SINK = "carbon_sink";

    private final PortalVisualPayloadMapper payloadMapper;
    private final ObjectMapper objectMapper;

    public PortalVisualService(PortalVisualPayloadMapper payloadMapper, ObjectMapper objectMapper) {
        this.payloadMapper = payloadMapper;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> carbonMapPayload() {
        return loadOrRefresh(KEY_CARBON_MAP, "portal/carbon-map-payload.json");
    }

    public Map<String, Object> carbonSinkPayload() {
        return loadOrRefresh(KEY_CARBON_SINK, "portal/carbon-sink-payload.json");
    }

    private synchronized Map<String, Object> loadOrRefresh(String key, String resourcePath) {
        try {
            Map<String, Object> resourcePayload = readResourcePayload(resourcePath);
            String resourceVersion = String.valueOf(resourcePayload.get("payloadVersion"));
            String currentJson = payloadMapper.selectPayloadJson(key);

            if (currentJson == null || currentJson.isBlank()) {
                payloadMapper.insertPayload(key, objectMapper.writeValueAsString(resourcePayload));
                currentJson = payloadMapper.selectPayloadJson(key);
            } else {
                Map<String, Object> currentPayload = objectMapper.readValue(
                        currentJson,
                        new TypeReference<Map<String, Object>>() {
                        }
                );
                String currentVersion = String.valueOf(currentPayload.get("payloadVersion"));
                if (!resourceVersion.equals(currentVersion)) {
                    payloadMapper.updatePayload(key, objectMapper.writeValueAsString(resourcePayload));
                    currentJson = payloadMapper.selectPayloadJson(key);
                }
            }
            return objectMapper.readValue(currentJson, new TypeReference<Map<String, Object>>() {
            });
        } catch (Exception e) {
            throw new IllegalStateException("读取门户可视化载荷失败: " + key, e);
        }
    }

    private Map<String, Object> readResourcePayload(String resourcePath) {
        try {
            ClassPathResource resource = new ClassPathResource(resourcePath);
            try (InputStream inputStream = resource.getInputStream()) {
                return objectMapper.readValue(inputStream, new TypeReference<Map<String, Object>>() {
                });
            }
        } catch (Exception e) {
            throw new IllegalStateException("读取门户可视化资源失败: " + resourcePath, e);
        }
    }
}
