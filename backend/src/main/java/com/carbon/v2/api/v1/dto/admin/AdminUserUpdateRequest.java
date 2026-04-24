package com.carbon.v2.api.v1.dto.admin;

import lombok.Data;

@Data
public class AdminUserUpdateRequest {

    private String realname;
    private Integer age;
    private String phone;
    private String address;
    private String role;
    private String status;
}
