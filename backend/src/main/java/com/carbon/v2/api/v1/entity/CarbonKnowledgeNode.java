package com.carbon.v2.api.v1.entity;

import lombok.Data;

@Data
public class CarbonKnowledgeNode {
    private Long id;
    private Long parentId;
    private String title;
    private String contentHtml;
    private String simpleExplain;
    private String storyJson;
    private Integer sortOrder;
}
