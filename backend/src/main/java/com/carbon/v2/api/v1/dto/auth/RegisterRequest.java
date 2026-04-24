package com.carbon.v2.api.v1.dto.auth;

import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.Pattern;

@Data
public class RegisterRequest {
    /**
     * account/password 目前用较“保守”的规则约束（仅字母/数字/_），
     * 目的是先把注册链路跑通并降低输入歧义；后续如果要支持邮箱/手机号登录，可再放宽并引入更严格的校验与归一化策略。
     */
    @NotBlank
    @Pattern(regexp = "^\\w{4,10}$", message = "account must be 4-10 chars of letters/numbers/_")
    private String account;

    @NotBlank
    @Pattern(regexp = "^\\w{6,12}$", message = "password must be 6-12 chars of letters/numbers/_")
    private String password;

    @NotBlank
    private String realname;

    @NotBlank
    private String phone;

    @NotBlank
    private String address;
}

