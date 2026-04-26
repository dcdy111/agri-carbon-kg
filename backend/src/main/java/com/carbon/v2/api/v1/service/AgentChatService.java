package com.carbon.v2.api.v1.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.web.client.RestTemplateBuilder;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.time.Duration;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 统一 Agent 网关服务：
 * 1. 前端只请求 Spring Boot 后端
 * 2. Spring Boot 再代理到 Flask agent_service
 * 3. 保持返回结构与 Flask Agent 原样一致
 */
@Service
public class AgentChatService {

    private static final Logger log = LoggerFactory.getLogger(AgentChatService.class);

    private final RestTemplate restTemplate;
    private final String agentBaseUrl;

    public AgentChatService(
            RestTemplateBuilder builder,
            @Value("${app.agent.base-url:http://127.0.0.1:5000}") String agentBaseUrl,
            @Value("${app.agent.connect-timeout-ms:5000}") long connectTimeoutMs,
            @Value("${app.agent.read-timeout-ms:120000}") long readTimeoutMs
    ) {
        this.restTemplate = builder
                .setConnectTimeout(Duration.ofMillis(connectTimeoutMs))
                .setReadTimeout(Duration.ofMillis(readTimeoutMs))
                .build();
        this.agentBaseUrl = stripTrailingSlash(agentBaseUrl);
    }

    public Map<String, Object> chat(Map<String, Object> body) {
        Map<String, Object> payload = normalizeChatPayload(body);
        return postForMap("/api/chat", payload);
    }

    public Map<String, Object> history(String sessionId) {
        String url = agentBaseUrl + "/api/chat/history?session_id=" + sessionId;
        try {
            ResponseEntity<Map> response = restTemplate.getForEntity(url, Map.class);
            return ensureMap(response.getBody());
        } catch (HttpStatusCodeException ex) {
            return buildProxyError("获取 Agent 历史失败", ex.getResponseBodyAsString(), ex.getStatusCode());
        } catch (ResourceAccessException ex) {
            return buildUnavailableError(ex);
        } catch (Exception ex) {
            log.error("读取 Agent 历史异常: sessionId={}, url={}", sessionId, url, ex);
            return buildUnexpectedError("获取 Agent 历史失败", ex);
        }
    }

    public Map<String, Object> sessions(String userKey) {
        String url = agentBaseUrl + "/api/chat/sessions?user_key=" + userKey;
        try {
            ResponseEntity<Map> response = restTemplate.getForEntity(url, Map.class);
            return ensureMap(response.getBody());
        } catch (HttpStatusCodeException ex) {
            return buildProxyError("获取 Agent 会话列表失败", ex.getResponseBodyAsString(), ex.getStatusCode());
        } catch (ResourceAccessException ex) {
            return buildUnavailableError(ex);
        } catch (Exception ex) {
            log.error("读取 Agent 会话列表异常: userKey={}, url={}", userKey, url, ex);
            return buildUnexpectedError("获取 Agent 会话列表失败", ex);
        }
    }

    public Map<String, Object> saveSession(Map<String, Object> body) {
        return postForMap("/api/chat/session", body == null ? Collections.emptyMap() : body);
    }

    public Map<String, Object> deleteSession(Map<String, Object> body) {
        return postForMap("/api/chat/session/delete", body == null ? Collections.emptyMap() : body);
    }

    public Map<String, Object> operators() {
        try {
            ResponseEntity<Map> response = restTemplate.getForEntity(agentBaseUrl + "/api/chat/operators", Map.class);
            return ensureMap(response.getBody());
        } catch (HttpStatusCodeException ex) {
            return buildProxyError("获取 Agent 算子列表失败", ex.getResponseBodyAsString(), ex.getStatusCode());
        } catch (ResourceAccessException ex) {
            return buildUnavailableError(ex);
        } catch (Exception ex) {
            log.error("读取 Agent 算子列表异常", ex);
            return buildUnexpectedError("获取 Agent 算子列表失败", ex);
        }
    }

    public Map<String, Object> calculate(Map<String, Object> body) {
        return postForMap("/api/chat/calculate", body == null ? Collections.emptyMap() : body);
    }

    private Map<String, Object> postForMap(String path, Map<String, Object> payload) {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<Map<String, Object>> entity = new HttpEntity<>(payload, headers);
        try {
            ResponseEntity<Map> response = restTemplate.postForEntity(agentBaseUrl + path, entity, Map.class);
            return ensureMap(response.getBody());
        } catch (HttpStatusCodeException ex) {
            return buildProxyError("调用 Agent 服务失败", ex.getResponseBodyAsString(), ex.getStatusCode());
        } catch (ResourceAccessException ex) {
            return buildUnavailableError(ex);
        } catch (Exception ex) {
            log.error("调用 Agent 服务异常: path={}, payload={}", path, payload, ex);
            return buildUnexpectedError("调用 Agent 服务失败", ex);
        }
    }

    private Map<String, Object> normalizeChatPayload(Map<String, Object> body) {
        Map<String, Object> source = body == null ? Collections.emptyMap() : body;
        Map<String, Object> payload = new LinkedHashMap<>();

        Object message = source.get("message");
        if (message == null && source.get("question") != null) {
            message = source.get("question");
        }
        payload.put("message", message == null ? "" : String.valueOf(message));

        Object sessionId = source.get("session_id");
        if (sessionId == null && source.get("sessionId") != null) {
            sessionId = source.get("sessionId");
        }
        if (sessionId != null && !String.valueOf(sessionId).trim().isEmpty()) {
            payload.put("session_id", String.valueOf(sessionId).trim());
        }

        Object contextDocs = source.get("context_docs");
        if (contextDocs == null && source.get("contextDocs") != null) {
            contextDocs = source.get("contextDocs");
        }
        if (contextDocs != null && !String.valueOf(contextDocs).trim().isEmpty()) {
            payload.put("context_docs", String.valueOf(contextDocs));
        }

        Object userKey = source.get("user_key");
        if (userKey == null && source.get("userKey") != null) {
            userKey = source.get("userKey");
        }
        if (userKey != null && !String.valueOf(userKey).trim().isEmpty()) {
            payload.put("user_key", String.valueOf(userKey).trim());
        }

        Object sessionTitle = source.get("session_title");
        if (sessionTitle == null && source.get("sessionTitle") != null) {
            sessionTitle = source.get("sessionTitle");
        }
        if (sessionTitle == null && source.get("title") != null) {
            sessionTitle = source.get("title");
        }
        if (sessionTitle != null && !String.valueOf(sessionTitle).trim().isEmpty()) {
            payload.put("session_title", String.valueOf(sessionTitle).trim());
        }

        @SuppressWarnings("unchecked")
        List<String> fileNames = (List<String>) source.get("fileNames");
        if ((contextDocs == null || String.valueOf(contextDocs).trim().isEmpty())
                && fileNames != null && !fileNames.isEmpty()) {
            payload.put("context_docs", "前端当前版本已关闭文件上传，历史兼容字段 fileNames=" + String.join(", ", fileNames));
        }
        return payload;
    }

    private Map<String, Object> ensureMap(Map<?, ?> body) {
        Map<String, Object> result = new LinkedHashMap<>();
        if (body == null) {
            result.put("success", false);
            result.put("error", "Agent 返回为空");
            return result;
        }
        for (Map.Entry<?, ?> entry : body.entrySet()) {
            result.put(String.valueOf(entry.getKey()), entry.getValue());
        }
        return result;
    }

    private Map<String, Object> buildUnavailableError(ResourceAccessException ex) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", false);
        result.put("error", "Agent 服务当前不可用，请确认 agent_service 已启动");
        result.put("details", ex.getMessage());
        return result;
    }

    private Map<String, Object> buildProxyError(String message, String responseBody, HttpStatus status) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", false);
        result.put("error", message);
        result.put("status", status.value());
        result.put("details", responseBody);
        return result;
    }

    private Map<String, Object> buildUnexpectedError(String message, Exception ex) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("success", false);
        result.put("error", message);
        result.put("details", ex.getClass().getSimpleName() + ": " + ex.getMessage());
        return result;
    }

    private String stripTrailingSlash(String value) {
        if (value == null) {
            return "http://127.0.0.1:5000";
        }
        String normalized = value.trim();
        return normalized.endsWith("/") ? normalized.substring(0, normalized.length() - 1) : normalized;
    }
}
