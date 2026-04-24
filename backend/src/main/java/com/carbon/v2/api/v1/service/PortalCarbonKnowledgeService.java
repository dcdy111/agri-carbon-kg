package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.CarbonKnowledgeNode;
import com.carbon.v2.api.v1.mapper.CarbonKnowledgeMapper;
import com.carbon.v2.api.v1.mapper.PortalVisualPayloadMapper;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class PortalCarbonKnowledgeService {

    private static final String KEY_EXTRAS = "carbon_knowledge_extras";

    private final CarbonKnowledgeMapper carbonKnowledgeMapper;
    private final PortalVisualPayloadMapper payloadMapper;
    private final ObjectMapper objectMapper;

    public PortalCarbonKnowledgeService(CarbonKnowledgeMapper carbonKnowledgeMapper,
                                        PortalVisualPayloadMapper payloadMapper,
                                        ObjectMapper objectMapper) {
        this.carbonKnowledgeMapper = carbonKnowledgeMapper;
        this.payloadMapper = payloadMapper;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> fullPayload() {
        Map<String, Object> root = new LinkedHashMap<>();
        root.put("tree", treeForPortal());
        Map<String, Object> extras = loadKnowledgeExtras();
        root.put("simpleExplains", extras.get("simpleExplains"));
        root.put("stories", extras.get("stories"));
        return root;
    }

    public List<Map<String, Object>> treeForPortal() {
        List<CarbonKnowledgeNode> all = carbonKnowledgeMapper.findAll();
        Map<Long, List<CarbonKnowledgeNode>> byParent = all.stream()
                .collect(Collectors.groupingBy(CarbonKnowledgeNode::getParentId));
        List<CarbonKnowledgeNode> roots = byParent.getOrDefault(0L, List.of()).stream()
                .sorted(Comparator.comparing(CarbonKnowledgeNode::getSortOrder).thenComparing(CarbonKnowledgeNode::getId))
                .collect(Collectors.toList());
        List<Map<String, Object>> out = new ArrayList<>();
        for (CarbonKnowledgeNode r : roots) {
            out.add(toCategory(r, byParent));
        }
        return out;
    }

    private synchronized Map<String, Object> loadKnowledgeExtras() {
        try {
            String json = payloadMapper.selectPayloadJson(KEY_EXTRAS);
            if (json == null || json.isBlank()) {
                Map<String, Object> seed = new LinkedHashMap<>();
                seed.put("simpleExplains", buildDefaultSimpleExplains());
                seed.put("stories", buildDefaultStories());
                payloadMapper.insertPayload(KEY_EXTRAS, objectMapper.writeValueAsString(seed));
                json = payloadMapper.selectPayloadJson(KEY_EXTRAS);
            }
            return objectMapper.readValue(json, new TypeReference<Map<String, Object>>() {
            });
        } catch (Exception e) {
            throw new IllegalStateException("读取碳效知识扩展载荷失败", e);
        }
    }

    private Map<String, Object> toCategory(CarbonKnowledgeNode node, Map<Long, List<CarbonKnowledgeNode>> byParent) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", node.getId());
        m.put("title", node.getTitle());
        List<CarbonKnowledgeNode> children = byParent.getOrDefault(node.getId(), List.of()).stream()
                .sorted(Comparator.comparing(CarbonKnowledgeNode::getSortOrder).thenComparing(CarbonKnowledgeNode::getId))
                .collect(Collectors.toList());
        List<Map<String, Object>> ch = new ArrayList<>();
        for (CarbonKnowledgeNode c : children) {
            Map<String, Object> leaf = new LinkedHashMap<>();
            leaf.put("id", c.getId());
            leaf.put("title", c.getTitle());
            leaf.put("content", c.getContentHtml() != null ? c.getContentHtml() : "");
            ch.add(leaf);
        }
        m.put("children", ch);
        return m;
    }

    private static Map<String, String> buildDefaultSimpleExplains() {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("碳排放", "简单说，就是我们在生产过程中“往空气里放了多少温室气体”。");
        m.put("碳汇", "可以理解为大地和植物在“帮我们吸碳、存碳”。");
        m.put("碳足迹", "就是一个产品从出生到使用全过程的“碳账单”。");
        m.put("碳排放强度", "同样产出下，谁排得更少，谁的强度更低。");
        m.put("碳效", "用更少的排放，换来更好的产出效率。");
        m.put("碳当量（CO₂e）", "把不同温室气体统一换算成二氧化碳，方便比较。");
        m.put("保护性耕作", "少翻土、多覆盖，既护地又减排。");
        m.put("测土配方施肥", "先“体检”土壤，再精准施肥，避免浪费和增排。");
        m.put("秸秆还田", "把秸秆还给土地，相当于给土壤“加有机营养”。");
        m.put("碳达峰", "排放先到峰值，再逐步下降。");
        m.put("碳中和", "通过减排+增汇，让净排放接近零。");
        m.put("碳普惠", "把大家的小减碳行为变成可记录、可激励的成果。");
        return m;
    }

    private static Map<String, Object> buildDefaultStories() {
        Map<String, Object> s = new LinkedHashMap<>();
        s.put("101", story("农场的一天：碳排放",
                "你是农场主，今天要处理秸秆和施肥。你怎么选？",
                List.of(
                        choice("A", "直接露天焚烧秸秆，肥料多撒一点", false,
                                "短期省事，但温室气体排放增加。", "这就是“碳排放”升高：向空气释放更多温室气体。"),
                        choice("B", "秸秆还田，按需施肥", true,
                                "排放减少，土壤也更健康。", "减少了额外排放，说明低碳管理能降低碳排放。")
                )));
        s.put("102", story("土地银行：碳汇",
                "把土壤想象成“碳存钱罐”，你要怎么经营？",
                List.of(
                        choice("A", "多做覆盖、少翻耕", true,
                                "土壤“存碳”能力提升。", "这就是碳汇增强：农田吸收并储存更多二氧化碳。"),
                        choice("B", "频繁深翻、清空地表残体", false,
                                "土壤有机质下降。", "碳汇能力变弱，地里“存不住碳”。")
                )));
        s.put("103", story("产品闯关：碳足迹",
                "一袋大米从田间到餐桌，需要经历很多环节。",
                List.of(
                        choice("A", "只看种植阶段排放", false,
                                "数据不完整。", "碳足迹强调全生命周期，不只看一个环节。"),
                        choice("B", "把种植、加工、运输都算上", true,
                                "得到更真实的碳足迹。", "碳足迹是全过程排放总和。")
                )));
        s.put("201", story("同产量PK：碳排放强度",
                "两块地都产1吨粮食，但排放不同。",
                List.of(
                        choice("A", "甲地排放更低", true,
                                "甲地更优。", "单位产出排放更低，即碳排放强度更小。"),
                        choice("B", "不看产量只看总排放", false,
                                "判断片面。", "强度看的是“每单位产出”的排放。")
                )));
        s.put("202", story("效率挑战：碳效",
                "目标是“排放更少、产出更多”。",
                List.of(
                        choice("A", "产量高但排放更高", false,
                                "不一定高碳效。", "碳效要综合看投入产出和排放约束。"),
                        choice("B", "稳产且单位排放更低", true,
                                "碳效提升。", "这就是更优的绿色生产效率。")
                )));
        s.put("203", story("统一计分：CO₂e",
                "你要比较甲烷、氧化亚氮和二氧化碳影响。",
                List.of(
                        choice("A", "各算各的，不折算", false,
                                "很难横向比较。", "不同气体增温效应不同，需要统一尺度。"),
                        choice("B", "全部折算成CO₂e", true,
                                "比较和决策更清晰。", "这就是碳当量的意义。")
                )));
        return s;
    }

    private static Map<String, Object> story(String title, String scene, List<Map<String, Object>> choices) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("storyTitle", title);
        m.put("scene", scene);
        m.put("choices", choices);
        return m;
    }

    private static Map<String, Object> choice(String label, String result, boolean good, String feedback, String explain) {
        Map<String, Object> c = new LinkedHashMap<>();
        c.put("label", label);
        c.put("result", result);
        c.put("good", good);
        c.put("feedback", feedback);
        c.put("explain", explain);
        return c;
    }
}
