package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.mapper.KgFactMapper;
import com.carbon.v2.api.v1.mapper.QaTemplateMapper;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

@Service
public class QaPortalService {

    private static final List<String> CROPS = Arrays.asList(
            "水稻", "小麦", "玉米", "大豆", "高粱", "谷子", "稻田", "旱地", "谷物", "豆类");

    private final QaTemplateMapper qaTemplateMapper;
    private final KgFactMapper kgFactMapper;
    private final KgQueryService kgQueryService;

    public QaPortalService(QaTemplateMapper qaTemplateMapper, KgFactMapper kgFactMapper, KgQueryService kgQueryService) {
        this.qaTemplateMapper = qaTemplateMapper;
        this.kgFactMapper = kgFactMapper;
        this.kgQueryService = kgQueryService;
    }

    public Map<String, Object> templates() {
        List<String> examples = qaTemplateMapper.listExamples();
        List<Map<String, String>> data = examples.stream().map(ex -> {
            Map<String, String> row = new LinkedHashMap<>();
            row.put("example", ex);
            return row;
        }).collect(Collectors.toList());
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("success", true);
        body.put("data", data);
        return body;
    }

    public Map<String, Object> ask(String question) {
        Map<String, Object> body = new LinkedHashMap<>();
        if (question == null || question.trim().isEmpty()) {
            body.put("success", false);
            body.put("message", "问题不能为空");
            return body;
        }
        String q = question.trim();
        String hitCrop = null;
        for (String c : CROPS) {
            if (q.contains(c)) {
                hitCrop = c;
                break;
            }
        }
        String answer;
        List<Map<String, String>> related = new ArrayList<>();
        if (hitCrop != null) {
            List<KgFact> facts = new ArrayList<>();
            facts.addAll(kgFactMapper.searchByKeyword("crops", hitCrop));
            facts.addAll(kgFactMapper.searchByKeyword("knowledge", hitCrop));
            facts.addAll(kgFactMapper.searchByKeyword("carbon", hitCrop));
            if (!facts.isEmpty()) {
                KgFact f = facts.get(0);
                answer = hitCrop + "：" + (f.getProperty() != null ? f.getProperty()
                        : (f.getRship() + " → " + f.getPname()));
            } else {
                answer = "已在知识库中检索「" + hitCrop + "」，建议补充更具体的描述。";
            }
            List<KgEdge> edges = kgQueryService.searchByEntity(hitCrop);
            for (KgEdge e : edges) {
                Map<String, String> rel = new LinkedHashMap<>();
                rel.put("entity", e.getEntity2().equals(hitCrop) ? e.getEntity1() : e.getEntity2());
                rel.put("relation", e.getRelation());
                related.add(rel);
            }
        } else {
            answer = "请尽量包含作物或农业概念关键词（如：水稻、小麦、玉米、大豆），以便精准检索。";
        }
        body.put("success", true);
        body.put("answer", answer);
        body.put("relatedEntities", related);
        return body;
    }
}
