package com.carbon.v2.api.v1.entity;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class User {
    private Long id;
    private String account;
    private String passwordHash;

    // 兼容旧系统字段（B 方案）
    private String realname;
    private Integer sex;
    private Integer age;
    private String idcard;
    private String phone;
    private String address;

    // 权限/会员
    private String role;   // USER/ADMIN/GOV...
    private String tier;   // FREE/PRO/GOV...
    private String status; // ACTIVE/DISABLED

    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}

