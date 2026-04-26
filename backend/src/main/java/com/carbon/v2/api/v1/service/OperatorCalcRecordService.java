package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.OperatorCalcRecord;
import com.carbon.v2.api.v1.entity.User;
import com.carbon.v2.api.v1.mapper.OperatorCalcRecordMapper;
import com.carbon.v2.api.v1.mapper.UserMapper;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class OperatorCalcRecordService {

    private final OperatorCalcRecordMapper operatorCalcRecordMapper;
    private final UserMapper userMapper;
    private final ObjectMapper objectMapper;

    public OperatorCalcRecordService(OperatorCalcRecordMapper operatorCalcRecordMapper,
                                     UserMapper userMapper,
                                     ObjectMapper objectMapper) {
        this.operatorCalcRecordMapper = operatorCalcRecordMapper;
        this.userMapper = userMapper;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> page(Authentication authentication, String operatorName, long page, int size) {
        Long userId = resolveCurrentUserId(authentication);
        if (userId == null || userId <= 0) {
            return fail("未登录或登录态已失效");
        }
        int safeSize = size <= 0 ? 10 : Math.min(size, 50);
        long safePage = page <= 0 ? 1 : page;
        long offset = (safePage - 1) * safeSize;
        long totalRows = operatorCalcRecordMapper.countByUserId(userId, normalizeKeyword(operatorName));
        List<OperatorCalcRecord> records = operatorCalcRecordMapper.selectPageByUserId(
                userId,
                normalizeKeyword(operatorName),
                offset,
                safeSize
        );
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("records", records);
        body.put("total", totalRows);
        body.put("page", safePage);
        body.put("size", safeSize);
        return body;
    }

    public Map<String, Object> save(Authentication authentication, Map<String, Object> body) {
        Long userId = resolveCurrentUserId(authentication);
        if (userId == null || userId <= 0) {
            return fail("未登录或登录态已失效");
        }
        OperatorCalcRecord row = buildRecord(body, userId);
        if (row == null) {
            return fail("缺少有效记录数据");
        }
        operatorCalcRecordMapper.insert(row);

        Map<String, Object> ok = new LinkedHashMap<>();
        ok.put("ok", true);
        ok.put("id", row.getId());
        return ok;
    }

    public Map<String, Object> update(Authentication authentication, long id, Map<String, Object> body) {
        if (id <= 0) {
            return fail("缺少有效 id");
        }
        Long userId = resolveCurrentUserId(authentication);
        if (userId == null || userId <= 0) {
            return fail("未登录或登录态已失效");
        }
        OperatorCalcRecord row = buildRecord(body, userId);
        if (row == null) {
            return fail("缺少有效记录数据");
        }
        OperatorCalcRecord current = operatorCalcRecordMapper.findById(id);
        if (current == null || current.getUserId() == null || !current.getUserId().equals(row.getUserId())) {
            return fail("记录不存在");
        }

        row.setId(id);
        operatorCalcRecordMapper.updateByIdAndUserId(row);

        Map<String, Object> ok = new LinkedHashMap<>();
        ok.put("ok", true);
        ok.put("id", id);
        return ok;
    }

    public Map<String, Object> delete(Authentication authentication, long id) {
        Long userId = resolveCurrentUserId(authentication);
        if (userId == null || userId <= 0) {
            return fail("未登录或登录态已失效");
        }
        OperatorCalcRecord current = operatorCalcRecordMapper.findById(id);
        if (current == null || current.getUserId() == null || current.getUserId() != userId) {
            return fail("记录不存在");
        }
        operatorCalcRecordMapper.deleteByIdAndUserId(id, userId);
        Map<String, Object> ok = new LinkedHashMap<>();
        ok.put("ok", true);
        return ok;
    }

    private static String buildSummary(OperatorCalcRecord row) {
        String valueText = row.getResultValue() == null ? "-" : String.format("%.4f", row.getResultValue());
        String unitText = row.getResultUnit() == null ? "" : row.getResultUnit();
        String desc = row.getResultDescription() == null ? "" : row.getResultDescription();
        String joined = (row.getOperatorName() + " -> " + valueText + " " + unitText).trim();
        return desc.isEmpty() ? joined : joined + " | " + desc;
    }

    private OperatorCalcRecord buildRecord(Map<String, Object> body, Long currentUserId) {
        String operatorKey = trimToEmpty(body.get("operatorKey"));
        String operatorName = trimToEmpty(body.get("operatorName"));
        Map<String, Object> result = asMap(body.get("result"));
        if (currentUserId == null || currentUserId <= 0) {
            return null;
        }
        if (operatorKey.isEmpty() || operatorName.isEmpty()) {
            return null;
        }
        if (result == null || result.isEmpty()) {
            return null;
        }

        OperatorCalcRecord row = new OperatorCalcRecord();
        row.setUserId(currentUserId);
        row.setOperatorKey(operatorKey);
        row.setOperatorName(operatorName);
        row.setCategory(trimToEmpty(body.get("category")));
        row.setInputParamsJson(writeJson(body.get("inputParams")));
        row.setResultValue(toDouble(result.get("value")));
        row.setResultUnit(trimToEmpty(result.get("unit")));
        row.setResultFormula(trimToNull(result.get("formula")));
        row.setResultDescription(trimToNull(result.get("description")));
        row.setResultReasoning(trimToNull(result.get("reasoning")));
        row.setSummary(buildSummary(row));
        return row;
    }

    private String writeJson(Object value) {
        try {
            return objectMapper.writeValueAsString(value == null ? Map.of() : value);
        } catch (JsonProcessingException e) {
            throw new IllegalArgumentException("输入参数序列化失败: " + e.getMessage(), e);
        }
    }

    private Long resolveCurrentUserId(Authentication authentication) {
        if (authentication == null || authentication.getPrincipal() == null) {
            return null;
        }
        String account = String.valueOf(authentication.getPrincipal()).trim();
        if (account.isEmpty()) {
            return null;
        }
        User user = userMapper.findByAccount(account);
        return user == null ? null : user.getId();
    }

    @SuppressWarnings("unchecked")
    private static Map<String, Object> asMap(Object value) {
        if (value instanceof Map<?, ?> map) {
            return (Map<String, Object>) map;
        }
        return null;
    }

    private static String normalizeKeyword(String value) {
        String trimmed = trimToNull(value);
        return trimmed == null ? null : trimmed;
    }

    private static Long toLong(Object value) {
        if (value == null) {
            return null;
        }
        try {
            return Long.valueOf(String.valueOf(value).trim());
        } catch (Exception ex) {
            return null;
        }
    }

    private static Double toDouble(Object value) {
        if (value == null || String.valueOf(value).trim().isEmpty()) {
            return null;
        }
        try {
            return Double.valueOf(String.valueOf(value).trim());
        } catch (Exception ex) {
            return null;
        }
    }

    private static String trimToNull(Object value) {
        String text = trimToEmpty(value);
        return text.isEmpty() ? null : text;
    }

    private static String trimToEmpty(Object value) {
        return value == null ? "" : String.valueOf(value).trim();
    }

    private static Map<String, Object> fail(String message) {
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("ok", false);
        result.put("message", message);
        return result;
    }
}
