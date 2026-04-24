package com.carbon.v2.config;

import com.carbon.v2.api.v1.dto.BaseResponse;
import org.springframework.core.MethodParameter;
import org.springframework.http.MediaType;
import org.springframework.http.server.ServerHttpRequest;
import org.springframework.http.server.ServerHttpResponse;
import org.springframework.web.bind.annotation.ControllerAdvice;
import org.springframework.web.servlet.mvc.method.annotation.ResponseBodyAdvice;

import java.util.UUID;

@ControllerAdvice
public class ResponseAdvice implements ResponseBodyAdvice<Object> {

    private static String nextRequestId() {
        return "req_" + UUID.randomUUID().toString().replace("-", "").substring(0, 16);
    }

    @Override
    public boolean supports(MethodParameter returnType, Class converterType) {
        return true;
    }

    @Override
    public Object beforeBodyWrite(Object body, MethodParameter returnType, MediaType selectedContentType,
                                  Class selectedConverterType, ServerHttpRequest request, ServerHttpResponse response) {
        // 旧版前端与门户接口：响应体已由控制器按 axios 约定构造，不再包一层 BaseResponse
        String path = request.getURI().getPath();
        if (path != null && returnsRawBody(path)) {
            return body;
        }
        if (body instanceof BaseResponse) {
            BaseResponse<?> resp = (BaseResponse<?>) body;
            if (resp.getRequestId() == null || resp.getRequestId().trim().isEmpty()) {
                resp.setRequestId(nextRequestId());
            }
            return resp;
        }

        BaseResponse<Object> wrapped = BaseResponse.ok(body);
        wrapped.setRequestId(nextRequestId());
        return wrapped;
    }

    private static boolean returnsRawBody(String path) {
        if (path == null) {
            return false;
        }
        String[] prefixes = {
                "/crop/", "/crops/", "/carbon/", "/knowledge/",
                "/relation/", "/path/", "/qa/", "/prediction/",
                "/agent/", "/knowledge/graph/",
                "/api/v1/crop/", "/api/v1/crops/", "/api/v1/carbon/", "/api/v1/knowledge/",
                "/api/v1/relation/", "/api/v1/path/", "/api/v1/qa/", "/api/v1/prediction/",
                "/api/v1/agent/", "/api/v1/knowledge/graph/",
                "/api/v1/portal/", "/api/v1/admin/",
                "/api/v1/operators/"
        };
        for (String p : prefixes) {
            if (path.startsWith(p)) {
                return true;
            }
        }
        return false;
    }
}
