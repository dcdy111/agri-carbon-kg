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

    // 当前项目只保留两种身份：USER / ADMIN；tier 字段继续保留给旧前端兼容。
    private String role;   // USER/ADMIN
    private String tier;   // FREE（兼容旧字段）
    private String status; // ACTIVE/DISABLED

    private LocalDateTime createdAt;
    private LocalDateTime updatedAt;
}
