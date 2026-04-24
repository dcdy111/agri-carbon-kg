package com.carbon.v2.api.v1.dto;

import lombok.Data;

@Data
public class BaseResponse<T> {
    private int code;
    private String message;
    private String requestId;
    private T data;

    public static <T> BaseResponse<T> ok(T data) {
        BaseResponse<T> resp = new BaseResponse<>();
        resp.code = 0;
        resp.message = "ok";
        resp.data = data;
        return resp;
    }

    public static <T> BaseResponse<T> error(int code, String message) {
        BaseResponse<T> resp = new BaseResponse<>();
        resp.code = code;
        resp.message = message;
        resp.data = null;
        return resp;
    }
}

