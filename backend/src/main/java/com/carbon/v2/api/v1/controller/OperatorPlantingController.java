package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.LiBoPlantingEmissionService;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * 农田种植业算子：系数法等业务入口。
 */
@RestController
@RequestMapping("/api/v1/operators")
public class OperatorPlantingController {

    private final LiBoPlantingEmissionService liBoPlantingEmissionService;

    public OperatorPlantingController(LiBoPlantingEmissionService liBoPlantingEmissionService) {
        this.liBoPlantingEmissionService = liBoPlantingEmissionService;
    }

    /**
     * 李波(2011) 六源系数法，返回 emissionKgC（kg C）。
     */
    @PostMapping("/planting-emission/coefficient")
    public Map<String, Object> plantingCoefficient(@RequestBody Map<String, Object> body) {
        return liBoPlantingEmissionService.computeCoefficientEmission(body);
    }
}
