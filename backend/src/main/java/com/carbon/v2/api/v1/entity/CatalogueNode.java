package com.carbon.v2.api.v1.entity;

import lombok.Data;

@Data
public class CatalogueNode {
    private Long id;
    private Long pid;
    private String title;
    private String url;
    private String contentHtml;
    private Integer sortOrder;
}
