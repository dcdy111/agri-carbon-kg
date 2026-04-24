package com.carbon.v2.api.v1.dto.user;

import lombok.Data;

import javax.validation.constraints.NotBlank;

@Data
public class UpdateProfileRequest {
    @NotBlank
    private String realname;

    @NotBlank
    private String phone;

    @NotBlank
    private String address;
}

