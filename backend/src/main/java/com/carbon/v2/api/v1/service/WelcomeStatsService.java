package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.mapper.CarbonKnowledgeMapper;
import com.carbon.v2.api.v1.mapper.CropRecordMapper;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class WelcomeStatsService {

    private final CropRecordMapper cropRecordMapper;
    private final KgQueryService kgQueryService;
    private final CarbonKnowledgeMapper carbonKnowledgeMapper;

    public WelcomeStatsService(CropRecordMapper cropRecordMapper,
                               KgQueryService kgQueryService,
                               CarbonKnowledgeMapper carbonKnowledgeMapper) {
        this.cropRecordMapper = cropRecordMapper;
        this.kgQueryService = kgQueryService;
        this.carbonKnowledgeMapper = carbonKnowledgeMapper;
    }

    public Map<String, Object> welcomePayload() {
        Map<String, Object> m = new LinkedHashMap<>();
        long cropN = cropRecordMapper.count();
        long kgN = kgQueryService.countFacts();
        long ckN = carbonKnowledgeMapper.count();
        List<Map<String, String>> heroStats = List.of(
                stat(String.valueOf(cropN), "农田测算记录"),
                stat(String.valueOf(kgN), "知识图谱事实"),
                stat(String.valueOf(ckN), "碳效知识词条")
        );
        m.put("heroStats", heroStats);
        Map<String, Object> meta = new LinkedHashMap<>();
        meta.put("cropRecordCount", cropN);
        meta.put("kgFactCount", kgN);
        meta.put("carbonKnowledgeCount", ckN);
        m.put("meta", meta);
        return m;
    }

    private static Map<String, String> stat(String value, String label) {
        Map<String, String> s = new LinkedHashMap<>();
        s.put("value", value);
        s.put("label", label);
        return s;
    }
}
