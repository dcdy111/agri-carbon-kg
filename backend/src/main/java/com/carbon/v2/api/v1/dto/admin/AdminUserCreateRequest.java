package com.carbon.v2.api.v1.dto.admin;

import lombok.Data;

import javax.validation.constraints.NotBlank;

@Data
public class AdminUserCreateRequest {

    @NotBlank
    private String account;

    @NotBlank
    private String password;

    private String realname;
    private Integer age;
    private String phone;
    private String address;
    /** USER / ADMIN / GOV */
    private String role = "USER";
}
