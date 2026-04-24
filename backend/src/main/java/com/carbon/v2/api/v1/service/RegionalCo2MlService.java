package com.carbon.v2.api.v1.service;

import ai.catboost.CatBoostError;
import ai.catboost.CatBoostModel;
import ai.catboost.CatBoostPredictions;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.ClassPathResource;
import org.springframework.stereotype.Service;

import javax.annotation.PostConstruct;
import java.io.InputStream;
import java.util.Map;
import java.util.Optional;

/**
 * 区域农田 CO₂ 排放强度（千克/亩）CatBoost 模型；model.cbm 由算子目录 {@code train_and_export_cbm.py} 生成。
 */
@Service
public class RegionalCo2MlService {

    private static final Logger log = LoggerFactory.getLogger(RegionalCo2MlService.class);

    private static final String MODEL_RESOURCE = "ml/regional-co2/model.cbm";

    /** 统计口径：1 公顷 = 15 亩 */
    private static final double MU_PER_QIAN_HECTARE = 1000.0 * 15.0;

    private CatBoostModel model;

    @PostConstruct
    public void loadModel() {
        ClassPathResource res = new ClassPathResource(MODEL_RESOURCE);
        if (!res.exists()) {
            log.warn("未找到 {}，机器学习预测将不可用", MODEL_RESOURCE);
            return;
        }
        try (InputStream in = res.getInputStream()) {
            model = CatBoostModel.loadModel(in);
            log.info("已加载区域农田 CO2 CatBoost 模型: {}", MODEL_RESOURCE);
        } catch (Exception e) {
            log.warn("加载 CatBoost 模型失败: {}", e.getMessage());
            model = null;
        }
    }

    public boolean isModelReady() {
        return model != null;
    }

    /**
     * @return 模型输出的强度（千克/亩），若模型未加载或预测失败则 empty
     */
    public Optional<Double> predictIntensityKgPerMu(Map<String, Object> body) {
        if (model == null) {
            return Optional.empty();
        }
        float[] vec = RegionalCo2FeatureBuilder.buildFeatureVector(body);
        try {
            CatBoostPredictions pred = model.predict(vec, new int[0]);
            double v = pred.get(0, 0);
            if (!Double.isFinite(v)) {
                return Optional.empty();
            }
            return Optional.of(v);
        } catch (CatBoostError e) {
            log.warn("CatBoost predict: {}", e.getMessage());
            return Optional.empty();
        }
    }

    /**
     * 区域 CO₂ 总量（吨）：强度(千克/亩) × 总播种面积对应亩数 / 1000。
     * 总亩数 = 农田农作物总播种面积_千公顷 × 1000(公顷/千公顷单位) × 15(亩/公顷)。
     */
    public Optional<Double> predictTotalCo2Tons(Map<String, Object> body) {
        Optional<Double> intensity = predictIntensityKgPerMu(body);
        if (intensity.isEmpty()) {
            return Optional.empty();
        }
        double qianHa = totalSownQianHa(body);
        double totalMu = qianHa * MU_PER_QIAN_HECTARE;
        if (totalMu <= 0) {
            return Optional.of(0.0);
        }
        double kg = intensity.get() * totalMu;
        return Optional.of(kg / 1000.0);
    }

    private static double totalSownQianHa(Map<String, Object> body) {
        Object o = body.get("农田农作物总播种面积_千公顷");
        if (o instanceof Number) {
            return ((Number) o).doubleValue();
        }
        if (o == null) {
            return 0;
        }
        try {
            return Double.parseDouble(String.valueOf(o).trim());
        } catch (Exception e) {
            return 0;
        }
    }
}
