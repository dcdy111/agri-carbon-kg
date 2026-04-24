package com.carbon.v2.api.v1.dto.portal;

import lombok.Data;

import javax.validation.constraints.Min;
import javax.validation.constraints.NotBlank;

@Data
public class CarbonTradeEstimateRequest {

    @NotBlank
    private String measureType;

    @Min(0)
    private double areaMu;

    @Min(1)
    private int years = 1;

    @Min(0)
    private double carbonPrice = 80;
}
