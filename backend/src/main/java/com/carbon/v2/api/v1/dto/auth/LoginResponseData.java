package com.carbon.v2.api.v1.dto.auth;

import lombok.Data;

@Data
public class LoginResponseData {
    private String accessToken;
    private int expiresIn;
    private UserData user;

    @Data
    public static class UserData {
        private Long id;
        private String account;
        private String realname;
        /**
         * 与登录页 sessionStorage 约定一致：0=管理员，1=普通用户。
         */
        private Integer role;
        private String tier;
    }
}
