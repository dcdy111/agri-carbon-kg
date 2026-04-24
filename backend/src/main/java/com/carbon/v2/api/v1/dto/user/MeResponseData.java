package com.carbon.v2.api.v1.dto.user;

import lombok.Data;

@Data
public class MeResponseData {
    private Long id;
    private String account;
    private String realname;
    private String phone;
    private String address;
    private String role;
    private String tier;
    private String status;
    private Quota quota;

    @Data
    public static class Quota {
        private int dailyReportLimit;
        private int dailyReportUsed;
        private int llmTokensLeft;
    }
}

