package com.carbon.v2.api.v1.dto.admin;

import lombok.Data;

import javax.validation.constraints.NotBlank;
import javax.validation.constraints.NotNull;

@Data
public class CatalogueUpsertRequest {

    private Long id;

    @NotNull
    private Long pid;

    @NotBlank
    private String title;

    private String url;

    private String contentHtml;

    private Integer sortOrder;
}
