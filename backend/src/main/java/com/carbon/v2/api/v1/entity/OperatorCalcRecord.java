package com.carbon.v2.api.v1.entity;

import lombok.Data;

import java.time.LocalDateTime;

@Data
public class OperatorCalcRecord {
    private Long id;
    private Long userId;
    private String operatorKey;
    private String operatorName;
    private String category;
    private String inputParamsJson;
    private Double resultValue;
    private String resultUnit;
    private String resultFormula;
    private String resultDescription;
    private String resultReasoning;
    private String summary;
    private LocalDateTime createdAt;
}
