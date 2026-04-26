package com.carbon.v2.config;

import com.carbon.v2.api.v1.dto.BaseResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.converter.HttpMessageNotReadableException;
import org.springframework.security.access.AccessDeniedException;
import org.springframework.security.core.AuthenticationException;
import org.springframework.validation.FieldError;
import org.springframework.web.bind.MethodArgumentNotValidException;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;

import java.util.HashMap;
import java.util.Map;

@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(MethodArgumentNotValidException.class)
    public BaseResponse<Map<String, Object>> handleValidation(MethodArgumentNotValidException ex) {
        Map<String, Object> data = new HashMap<>();
        Map<String, String> fields = new HashMap<>();
        for (FieldError fe : ex.getBindingResult().getFieldErrors()) {
            fields.put(fe.getField(), fe.getDefaultMessage());
        }
        data.put("fields", fields);
        BaseResponse<Map<String, Object>> resp = BaseResponse.error(1001, "invalid parameters");
        resp.setData(data);
        return resp;
    }

    @ExceptionHandler(HttpMessageNotReadableException.class)
    public BaseResponse<Void> handleBadJson(HttpMessageNotReadableException ex) {
        return BaseResponse.error(1001, "invalid json");
    }

    @ExceptionHandler(AuthenticationException.class)
    public BaseResponse<Void> handleAuth(AuthenticationException ex) {
        return BaseResponse.error(1002, "unauthenticated");
    }

    @ExceptionHandler(AccessDeniedException.class)
    public BaseResponse<Void> handleDenied(AccessDeniedException ex) {
        return BaseResponse.error(1003, "forbidden");
    }

    @ExceptionHandler(Exception.class)
    public BaseResponse<Void> handleAny(Exception ex) {
        log.error("未处理异常", ex);
        return BaseResponse.error(5000, "internal error");
    }
}
