package com.carbon.v2.api.v1.entity;

import lombok.Data;

@Data
public class KgEdge {
    private Long id;
    private String entity1;
    private String relation;
    private String entity2;
}
