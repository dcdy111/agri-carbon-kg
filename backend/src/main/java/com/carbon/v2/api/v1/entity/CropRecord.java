package com.carbon.v2.api.v1.entity;

import com.fasterxml.jackson.annotation.JsonProperty;
import lombok.Data;

@Data
public class CropRecord {
    private Long cropId;
    private String cropName;
    private String month;
    private Double fertilizer;
    private Double pesticide;
    private Double area;
    /** 灌溉 */
    private Double irrigate;
    private Double film;
    @JsonProperty("Wm")
    private Double wm;
    @JsonProperty("Gs")
    private Double gs;
    private Double coefficient;
    private Double absorption;
    private Double output;
    private Double emissionIntensity;
    private Double absorptionIntensity;
    private Double carbonSink;
}
