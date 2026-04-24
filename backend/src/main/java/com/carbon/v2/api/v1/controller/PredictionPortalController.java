package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.PredictionService;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * 区域 CO2 预测：请求体为中文键名，与前端 calculate 组件一致。
 */
@RestController
public class PredictionPortalController {

    private final PredictionService predictionService;

    public PredictionPortalController(PredictionService predictionService) {
        this.predictionService = predictionService;
    }

    @PostMapping({"/api/v1/prediction/co2-emission", "/prediction/co2-emission"})
    public Map<String, Object> predict(@RequestBody Map<String, Object> body) {
        return predictionService.predictCo2(body);
    }
}
