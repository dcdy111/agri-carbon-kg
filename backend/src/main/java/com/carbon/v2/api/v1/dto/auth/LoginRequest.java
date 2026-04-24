package com.carbon.v2.api.v1.dto.auth;

import lombok.Data;

import javax.validation.constraints.NotBlank;

@Data
public class LoginRequest {
    @NotBlank
    private String account;
    @NotBlank
    private String password;
}

