package com.carbon.v2.api.v1.service;

import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.Resource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.stream.Collectors;

import static java.util.Map.entry;

@Service
public class PortalCarbonKnowledgeService {

    private static final String KNOWLEDGE_RESOURCE = "classpath:portal/carbon-knowledge-base-v2.json";

    private static final Map<String, String> FIELD_LABELS = Map.ofEntries(
            entry("definition", "核心定义"),
            entry("description", "概述"),
            entry("formula", "关系公式"),
            entry("summary", "摘要"),
            entry("mainSources", "主要来源"),
            entry("mainSinks", "主要固碳途径"),
            entry("mainEmissionSource", "主要排放源"),
            entry("mainAdvantage", "主要优势"),
            entry("mainStandards", "主要标准"),
            entry("keyActions", "关键行动"),
            entry("keyPolicies", "重点政策"),
            entry("nationalStrategies", "国家战略"),
            entry("supportMeasures", "支持措施"),
            entry("reductionPotential", "减排潜力"),
            entry("reductionTechnologies", "减排技术"),
            entry("energySavingTechnologies", "节能技术"),
            entry("technologies", "关键技术"),
            entry("conditions", "适用条件"),
            entry("factors", "影响因素"),
            entry("policyFactors", "政策因素"),
            entry("structureFactors", "结构因素"),
            entry("naturalFactors", "自然因素"),
            entry("inputFactors", "投入因素"),
            entry("benefits", "综合收益"),
            entry("advantage", "优势"),
            entry("advantages", "优势"),
            entry("limitation", "局限性"),
            entry("currentStatus", "当前情况"),
            entry("challenges", "面临挑战"),
            entry("opportunities", "发展机遇"),
            entry("potential", "发展潜力"),
            entry("overallPotential", "整体潜力"),
            entry("sustainablePotential", "可持续潜力"),
            entry("priorityAreas", "重点方向"),
            entry("comparisonNotes", "对比说明"),
            entry("comparisonWithChemical", "与化肥对比"),
            entry("comparison", "对比分析"),
            entry("systemComparison", "系统对比"),
            entry("irrigationComparison", "灌溉方式对比"),
            entry("interpretation", "解读"),
            entry("improvement", "提升方向"),
            entry("applicationInAgriculture", "农业应用"),
            entry("systemDescription", "系统说明"),
            entry("carbonBalance", "碳平衡"),
            entry("annualSOCIncrease", "年均土壤有机碳增量"),
            entry("chinaSOC", "中国土壤有机碳"),
            entry("globalAverage", "全球平均水平"),
            entry("benchmark", "基准值"),
            entry("unit", "单位"),
            entry("source", "来源"),
            entry("sourceUrl", "来源链接"),
            entry("keyMetrics", "关键指标"),
            entry("keyData", "关键数据"),
            entry("chinaData", "中国数据"),
            entry("chinaProgress", "中国进展"),
            entry("target", "目标与行动"),
            entry("metrics", "指标说明"),
            entry("comparisonTable", "对比数据"),
            entry("images", "配图")
    );

    private static final Map<String, String> DIFFICULTY_LABELS = Map.of(
            "beginner", "入门",
            "intermediate", "进阶",
            "advanced", "深入"
    );

    private final ObjectMapper objectMapper;
    private volatile Map<String, Object> cachedPayload;

    public PortalCarbonKnowledgeService(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> fullPayload() {
        Map<String, Object> local = cachedPayload;
        if (local != null) {
            return local;
        }
        synchronized (this) {
            if (cachedPayload == null) {
                cachedPayload = buildPayload();
            }
            return cachedPayload;
        }
    }

    private Map<String, Object> buildPayload() {
        try {
            Resource resource = new PathMatchingResourcePatternResolver().getResource(KNOWLEDGE_RESOURCE);
            try (InputStream in = resource.getInputStream()) {
                JsonNode root = objectMapper.readTree(in);
                LinkedHashMap<String, Map<String, Object>> topicMap = new LinkedHashMap<>();
                List<Map<String, Object>> articleIndex = new ArrayList<>();
                List<Map<String, Object>> modules = buildModules(root.path("modules"), topicMap, articleIndex);

                hydrateRelatedTopics(topicMap);

                Map<String, Object> meta = objectMapper.convertValue(root.path("meta"), new TypeReference<LinkedHashMap<String, Object>>() {});
                meta.put("title", "碳知百科");
                meta.put("moduleCount", modules.size());
                meta.put("articleCount", topicMap.size());
                meta.put("searchHint", "搜索概念、作物、排放来源、政策标准");

                LinkedHashMap<String, Object> payload = new LinkedHashMap<>();
                payload.put("meta", meta);
                payload.put("modules", modules);
                payload.put("articleIndex", articleIndex);
                payload.put("topicMap", topicMap);
                payload.put("defaultArticleId", resolveDefaultArticleId(modules));
                return payload;
            }
        } catch (Exception e) {
            throw new IllegalStateException("读取碳知百科数据失败", e);
        }
    }

    private List<Map<String, Object>> buildModules(JsonNode modulesNode,
                                                   Map<String, Map<String, Object>> topicMap,
                                                   List<Map<String, Object>> articleIndex) {
        List<Map<String, Object>> modules = new ArrayList<>();
        if (!modulesNode.isArray()) {
            return modules;
        }
        for (JsonNode moduleNode : modulesNode) {
            String moduleId = text(moduleNode, "id");
            String moduleTitle = text(moduleNode, "title");
            String moduleDescription = text(moduleNode, "description");

            JsonNode topics = moduleNode.path("topics");
            List<String> childTopicIds = new ArrayList<>();
            List<String> childTopicTitles = new ArrayList<>();
            for (JsonNode topic : iterable(topics)) {
                if (notBlank(text(topic, "id"))) {
                    childTopicIds.add(text(topic, "id"));
                }
                if (notBlank(text(topic, "title"))) {
                    childTopicTitles.add(text(topic, "title"));
                }
            }

            Map<String, Object> moduleArticle = buildModuleArticle(moduleNode, childTopicIds, childTopicTitles);
            topicMap.put(moduleId, moduleArticle);
            articleIndex.add(toArticleIndex(moduleArticle));

            List<Map<String, Object>> children = new ArrayList<>();
            for (JsonNode topicNode : iterable(topics)) {
                children.add(buildNavNode(topicNode, moduleId, moduleTitle, moduleId, moduleTitle, topicMap, articleIndex));
            }

            LinkedHashMap<String, Object> module = new LinkedHashMap<>();
            module.put("id", moduleId);
            module.put("title", moduleTitle);
            module.put("description", moduleDescription);
            module.put("icon", text(moduleNode, "icon"));
            module.put("color", text(moduleNode, "color"));
            module.put("articleId", moduleId);
            module.put("children", children);
            modules.add(module);
        }
        return modules;
    }

    private Map<String, Object> buildNavNode(JsonNode topicNode,
                                             String moduleId,
                                             String moduleTitle,
                                             String parentId,
                                             String parentTitle,
                                             Map<String, Map<String, Object>> topicMap,
                                             List<Map<String, Object>> articleIndex) {
        String topicId = text(topicNode, "id");
        JsonNode childrenNode = topicNode.path("children");
        List<String> childTopicIds = new ArrayList<>();
        for (JsonNode childNode : iterable(childrenNode)) {
            if (notBlank(text(childNode, "id"))) {
                childTopicIds.add(text(childNode, "id"));
            }
        }

        Map<String, Object> article = buildTopicArticle(topicNode, moduleId, moduleTitle, parentId, parentTitle, childTopicIds);
        topicMap.put(topicId, article);
        articleIndex.add(toArticleIndex(article));

        List<Map<String, Object>> children = new ArrayList<>();
        for (JsonNode childNode : iterable(childrenNode)) {
            children.add(buildNavNode(childNode, moduleId, moduleTitle, topicId, text(topicNode, "title"), topicMap, articleIndex));
        }

        LinkedHashMap<String, Object> nav = new LinkedHashMap<>();
        nav.put("id", topicId);
        nav.put("title", text(topicNode, "title"));
        nav.put("summary", text(topicNode, "summary"));
        nav.put("articleId", topicId);
        nav.put("contentType", text(topicNode, "contentType"));
        nav.put("children", children);
        return nav;
    }

    private Map<String, Object> buildModuleArticle(JsonNode moduleNode, List<String> childTopicIds, List<String> childTopicTitles) {
        LinkedHashMap<String, Object> article = new LinkedHashMap<>();
        String moduleId = text(moduleNode, "id");
        String moduleTitle = text(moduleNode, "title");
        String moduleDescription = text(moduleNode, "description");

        article.put("id", moduleId);
        article.put("moduleId", moduleId);
        article.put("moduleTitle", moduleTitle);
        article.put("parentId", null);
        article.put("parentTitle", null);
        article.put("title", moduleTitle);
        article.put("subtitle", moduleDescription);
        article.put("summary", moduleDescription);
        article.put("contentType", "module");
        article.put("pageTemplate", "module");
        article.put("difficulty", "overview");
        article.put("difficultyLabel", "总览");
        article.put("readingTime", null);
        article.put("tags", List.of("碳知百科", moduleTitle));
        article.put("heroMedia", null);
        article.put("images", List.of());
        article.put("sources", List.of());
        article.put("keyMetrics", List.of(
                metric("模块定位", moduleDescription),
                metric("内容规模", childTopicIds.size() + " 个主题"),
                metric("推荐阅读方式", "先总览，再进入具体词条")
        ));
        article.put("comparisonTable", null);
        article.put("toolLinks", defaultToolLinks(moduleTitle));
        article.put("childTopicIds", childTopicIds);
        article.put("breadcrumbs", List.of(crumb(moduleId, moduleTitle)));

        List<Map<String, Object>> blocks = new ArrayList<>();
        blocks.add(calloutBlock("module-overview", "模块说明", moduleDescription, "info"));
        if (!childTopicTitles.isEmpty()) {
            blocks.add(bulletListBlock("module-topics", "本模块包含", childTopicTitles));
        }
        article.put("contentBlocks", blocks);
        article.put("anchors", anchorsFromBlocks(blocks));
        article.put("relatedTopicIds", childTopicIds.stream().limit(4).collect(Collectors.toList()));
        return article;
    }

    private Map<String, Object> buildTopicArticle(JsonNode topicNode,
                                                  String moduleId,
                                                  String moduleTitle,
                                                  String parentId,
                                                  String parentTitle,
                                                  List<String> childTopicIds) {
        LinkedHashMap<String, Object> article = new LinkedHashMap<>();
        String articleId = text(topicNode, "id");
        String title = text(topicNode, "title");
        String subtitle = text(topicNode, "subtitle");
        String summary = text(topicNode, "summary");
        String contentType = text(topicNode, "contentType");
        JsonNode contentNode = topicNode.path("content");
        List<Map<String, Object>> images = extractImages(topicNode.path("images"));
        List<Map<String, Object>> sources = collectSources(contentNode, images);
        Map<String, Object> comparisonTable = findComparisonTable(contentNode);
        List<Map<String, String>> primaryMetrics = collectPrimaryMetrics(contentNode);

        article.put("id", articleId);
        article.put("moduleId", moduleId);
        article.put("moduleTitle", moduleTitle);
        article.put("parentId", Objects.equals(parentId, moduleId) ? moduleId : parentId);
        article.put("parentTitle", Objects.equals(parentId, moduleId) ? moduleTitle : parentTitle);
        article.put("title", title);
        article.put("subtitle", blankToNull(subtitle));
        article.put("summary", blankToNull(summary));
        article.put("contentType", contentType);
        article.put("pageTemplate", resolvePageTemplate(contentType, childTopicIds));
        article.put("difficulty", text(topicNode, "difficulty"));
        article.put("difficultyLabel", difficultyLabel(text(topicNode, "difficulty")));
        article.put("readingTime", topicNode.path("readingTime").isNumber() ? topicNode.path("readingTime").asInt() : null);
        article.put("tags", scalarArray(topicNode.path("tags")));
        article.put("heroMedia", images.isEmpty() ? null : images.get(0));
        article.put("images", images);
        article.put("sources", sources);
        article.put("keyMetrics", primaryMetrics);
        article.put("comparisonTable", comparisonTable);
        article.put("toolLinks", defaultToolLinks(title));
        article.put("childTopicIds", childTopicIds);
        article.put("breadcrumbs", buildBreadcrumbs(moduleId, moduleTitle, parentId, parentTitle, articleId, title));

        List<Map<String, Object>> blocks = buildContentBlocks(topicNode, contentNode, images, sources, comparisonTable, childTopicIds);
        article.put("contentBlocks", blocks);
        article.put("anchors", anchorsFromBlocks(blocks));
        article.put("relatedTopicIds", new ArrayList<>());
        return article;
    }

    private List<Map<String, Object>> buildContentBlocks(JsonNode topicNode,
                                                         JsonNode contentNode,
                                                         List<Map<String, Object>> images,
                                                         List<Map<String, Object>> sources,
                                                         Map<String, Object> comparisonTable,
                                                         List<String> childTopicIds) {
        List<Map<String, Object>> blocks = new ArrayList<>();
        Set<String> handled = new LinkedHashSet<>();

        String summary = text(topicNode, "summary");
        if (notBlank(summary)) {
            blocks.add(calloutBlock("summary", "为什么重要", summary, "summary"));
        }

        if (contentNode.isObject()) {
            appendTextBlock(contentNode, "definition", "核心定义", blocks, handled, "definition");
            appendTextBlock(contentNode, "description", "概述", blocks, handled, "paragraph");
            appendTextBlock(contentNode, "formula", "关系公式", blocks, handled, "callout");

            appendScalarListBlock(contentNode, "mainSources", blocks, handled);
            appendScalarListBlock(contentNode, "mainSinks", blocks, handled);
            appendScalarListBlock(contentNode, "keyActions", blocks, handled);
            appendScalarListBlock(contentNode, "mainStandards", blocks, handled);
            appendScalarListBlock(contentNode, "technologies", blocks, handled);
            appendScalarListBlock(contentNode, "keyPolicies", blocks, handled);

            appendMetricGrid(contentNode, "keyMetrics", blocks, handled);
            appendMetricGrid(contentNode, "keyData", blocks, handled);
            appendMetricGrid(contentNode, "chinaData", blocks, handled);
            appendMetricGrid(contentNode, "target", blocks, handled);
            appendMetricGrid(contentNode, "chinaProgress", blocks, handled);
            appendMetricGrid(contentNode, "reductionPotential", blocks, handled);
            appendMetricGrid(contentNode, "comparison", blocks, handled);
            appendMetricGrid(contentNode, "systemComparison", blocks, handled);
            appendMetricGrid(contentNode, "irrigationComparison", blocks, handled);
            appendMetricGrid(contentNode, "advantages", blocks, handled);
            appendMetricGrid(contentNode, "benefits", blocks, handled);

            appendObjectArrayBlock(contentNode, "metrics", blocks, handled);
            appendObjectArrayBlock(contentNode, "technologies", blocks, handled);

            if (comparisonTable != null) {
                blocks.add(comparisonTableBlock("comparison-table", "对比数据", comparisonTable));
                handled.add("comparisonTable");
            }

            for (Map.Entry<String, JsonNode> field : iterableFields(contentNode)) {
                if (handled.contains(field.getKey()) || "source".equals(field.getKey()) || "sourceUrl".equals(field.getKey())) {
                    continue;
                }
                appendGenericBlock(field.getKey(), field.getValue(), blocks);
            }
        }

        if (!childTopicIds.isEmpty()) {
            blocks.add(calloutBlock("children-hint", "继续阅读", "本篇包含多个子主题，建议先浏览概览，再按兴趣深入具体词条。", "success"));
        }

        if (!images.isEmpty()) {
            blocks.add(imageGalleryBlock("image-gallery", "配图与场景", images));
        }

        if (!sources.isEmpty()) {
            blocks.add(sourceListBlock("source-list", "资料来源", sources));
        }

        if (blocks.isEmpty()) {
            blocks.add(calloutBlock("fallback", "内容整理中", "该词条已纳入碳知百科，详细内容正在结构化整理。", "info"));
        }
        return blocks;
    }

    private void appendTextBlock(JsonNode contentNode,
                                 String fieldName,
                                 String title,
                                 List<Map<String, Object>> blocks,
                                 Set<String> handled,
                                 String type) {
        JsonNode node = contentNode.path(fieldName);
        if (!node.isTextual() || !notBlank(node.asText())) {
            return;
        }
        if ("definition".equals(type)) {
            blocks.add(definitionBlock(fieldName, title, node.asText()));
        } else if ("callout".equals(type)) {
            blocks.add(calloutBlock(fieldName, title, node.asText(), "info"));
        } else {
            blocks.add(paragraphBlock(fieldName, title, node.asText()));
        }
        handled.add(fieldName);
    }

    private void appendScalarListBlock(JsonNode contentNode,
                                       String fieldName,
                                       List<Map<String, Object>> blocks,
                                       Set<String> handled) {
        List<String> items = scalarArray(contentNode.path(fieldName));
        if (items.isEmpty()) {
            return;
        }
        blocks.add(bulletListBlock(fieldName, labelOf(fieldName), items));
        handled.add(fieldName);
    }

    private void appendMetricGrid(JsonNode contentNode,
                                  String fieldName,
                                  List<Map<String, Object>> blocks,
                                  Set<String> handled) {
        JsonNode node = contentNode.path(fieldName);
        if (!node.isObject()) {
            return;
        }
        List<Map<String, String>> items = flattenMetrics(node, "");
        if (items.isEmpty()) {
            return;
        }
        blocks.add(metricGridBlock(fieldName, labelOf(fieldName), items));
        handled.add(fieldName);
    }

    private void appendObjectArrayBlock(JsonNode contentNode,
                                        String fieldName,
                                        List<Map<String, Object>> blocks,
                                        Set<String> handled) {
        JsonNode node = contentNode.path(fieldName);
        if (!node.isArray() || !containsObject(node)) {
            return;
        }
        List<Map<String, String>> items = new ArrayList<>();
        for (JsonNode item : iterable(node)) {
            if (!item.isObject()) {
                continue;
            }
            String title = firstNonBlank(text(item, "name"), text(item, "title"), text(item, "label"));
            String meta = firstNonBlank(text(item, "unit"), text(item, "metric"), text(item, "tag"));
            String text = firstNonBlank(text(item, "description"), text(item, "result"), text(item, "summary"));
            if (notBlank(title) || notBlank(text)) {
                LinkedHashMap<String, String> entry = new LinkedHashMap<>();
                entry.put("title", notBlank(title) ? title : labelOf(fieldName));
                entry.put("meta", blankToNull(meta));
                entry.put("text", notBlank(text) ? text : joinScalarFields(item));
                items.add(entry);
            }
        }
        if (!items.isEmpty()) {
            blocks.add(stepsBlock(fieldName, labelOf(fieldName), items));
            handled.add(fieldName);
        }
    }

    private void appendGenericBlock(String fieldName, JsonNode node, List<Map<String, Object>> blocks) {
        if (node == null || node.isNull() || node.isMissingNode()) {
            return;
        }
        String title = labelOf(fieldName);
        if (node.isTextual() && notBlank(node.asText())) {
            blocks.add(paragraphBlock(fieldName, title, node.asText()));
            return;
        }
        if (node.isArray()) {
            List<String> scalars = scalarArray(node);
            if (!scalars.isEmpty()) {
                blocks.add(bulletListBlock(fieldName, title, scalars));
                return;
            }
            if (containsObject(node)) {
                List<Map<String, String>> items = new ArrayList<>();
                for (JsonNode item : iterable(node)) {
                    if (item.isObject()) {
                        LinkedHashMap<String, String> entry = new LinkedHashMap<>();
                        entry.put("title", firstNonBlank(text(item, "name"), text(item, "title"), text(item, "label"), title));
                        entry.put("meta", firstNonBlank(text(item, "unit"), text(item, "metric")));
                        entry.put("text", joinScalarFields(item));
                        items.add(entry);
                    }
                }
                if (!items.isEmpty()) {
                    blocks.add(stepsBlock(fieldName, title, items));
                }
            }
            return;
        }
        if (looksLikeComparisonTable(node)) {
            blocks.add(comparisonTableBlock(fieldName, title, objectMapper.convertValue(node, new TypeReference<LinkedHashMap<String, Object>>() {})));
            return;
        }
        if (node.isObject()) {
            List<Map<String, String>> items = flattenMetrics(node, "");
            if (!items.isEmpty()) {
                blocks.add(metricGridBlock(fieldName, title, items));
            }
        }
    }

    private List<Map<String, String>> collectPrimaryMetrics(JsonNode contentNode) {
        JsonNode primary = contentNode.path("keyMetrics");
        if (primary.isObject()) {
            return flattenMetrics(primary, "");
        }
        JsonNode fallback = contentNode.path("keyData");
        if (fallback.isObject()) {
            return flattenMetrics(fallback, "");
        }
        if (contentNode.isObject()) {
            for (Map.Entry<String, JsonNode> field : iterableFields(contentNode)) {
                if (field.getValue().isObject()) {
                    List<Map<String, String>> items = flattenMetrics(field.getValue(), "");
                    if (!items.isEmpty()) {
                        return items;
                    }
                }
            }
        }
        return List.of();
    }

    private Map<String, Object> findComparisonTable(JsonNode contentNode) {
        if (!contentNode.isObject()) {
            return null;
        }
        for (Map.Entry<String, JsonNode> field : iterableFields(contentNode)) {
            if ("comparisonTable".equals(field.getKey()) && looksLikeComparisonTable(field.getValue())) {
                return objectMapper.convertValue(field.getValue(), new TypeReference<LinkedHashMap<String, Object>>() {});
            }
        }
        return null;
    }

    private List<Map<String, Object>> extractImages(JsonNode imagesNode) {
        List<Map<String, Object>> images = new ArrayList<>();
        if (!imagesNode.isArray()) {
            return images;
        }
        for (JsonNode imageNode : iterable(imagesNode)) {
            if (!notBlank(text(imageNode, "url"))) {
                continue;
            }
            LinkedHashMap<String, Object> image = new LinkedHashMap<>();
            image.put("url", text(imageNode, "url"));
            image.put("sourceUrl", firstNonBlank(text(imageNode, "sourceUrl"), text(imageNode, "url")));
            image.put("description", text(imageNode, "description"));
            image.put("source", text(imageNode, "source"));
            image.put("license", text(imageNode, "license"));
            images.add(image);
        }
        return images;
    }

    private List<Map<String, Object>> collectSources(JsonNode contentNode, List<Map<String, Object>> images) {
        LinkedHashSet<String> seen = new LinkedHashSet<>();
        List<Map<String, Object>> sources = new ArrayList<>();

        String sourceName = text(contentNode, "source");
        String sourceUrl = text(contentNode, "sourceUrl");
        if (notBlank(sourceName) || notBlank(sourceUrl)) {
            sources.add(sourceEntry(firstNonBlank(sourceName, "权威资料"), sourceUrl, sourceName));
            seen.add(firstNonBlank(sourceUrl, sourceName));
        }

        for (Map<String, Object> image : images) {
            String imageUrl = Objects.toString(image.get("url"), null);
            String imageSourceUrl = firstNonBlank(Objects.toString(image.get("sourceUrl"), null), imageUrl);
            if (!notBlank(imageSourceUrl) || seen.contains(imageSourceUrl)) {
                continue;
            }
            String source = Objects.toString(image.get("source"), "图片来源");
            String note = firstNonBlank(Objects.toString(image.get("description"), null), Objects.toString(image.get("license"), null));
            sources.add(sourceEntry(source, imageSourceUrl, note));
            seen.add(imageSourceUrl);
        }
        return sources;
    }

    private void hydrateRelatedTopics(Map<String, Map<String, Object>> topicMap) {
        for (Map<String, Object> article : topicMap.values()) {
            LinkedHashSet<String> related = new LinkedHashSet<>();

            String id = Objects.toString(article.get("id"), null);
            String moduleId = Objects.toString(article.get("moduleId"), null);
            String parentId = Objects.toString(article.get("parentId"), null);

            List<String> childIds = castStringList(article.get("childTopicIds"));
            for (String childId : childIds) {
                if (!Objects.equals(childId, id) && topicMap.containsKey(childId)) {
                    related.add(childId);
                }
            }

            for (Map<String, Object> candidate : topicMap.values()) {
                String candidateId = Objects.toString(candidate.get("id"), null);
                if (Objects.equals(candidateId, id)) {
                    continue;
                }
                if (Objects.equals(parentId, candidate.get("parentId")) && notBlank(parentId)) {
                    related.add(candidateId);
                }
                if (related.size() >= 4) {
                    break;
                }
            }

            if (related.size() < 4) {
                for (Map<String, Object> candidate : topicMap.values()) {
                    String candidateId = Objects.toString(candidate.get("id"), null);
                    if (Objects.equals(candidateId, id)) {
                        continue;
                    }
                    if (Objects.equals(moduleId, candidate.get("moduleId"))) {
                        related.add(candidateId);
                    }
                    if (related.size() >= 4) {
                        break;
                    }
                }
            }

            article.put("relatedTopicIds", new ArrayList<>(related).subList(0, Math.min(related.size(), 4)));
        }
    }

    private String resolveDefaultArticleId(List<Map<String, Object>> modules) {
        if (modules.isEmpty()) {
            return null;
        }
        Object childrenObj = modules.get(0).get("children");
        if (childrenObj instanceof List<?> children && !children.isEmpty()) {
            Object firstChild = children.get(0);
            if (firstChild instanceof Map<?, ?> childMap) {
                Object articleId = childMap.get("articleId");
                if (articleId != null) {
                    return articleId.toString();
                }
            }
        }
        Object articleId = modules.get(0).get("articleId");
        return articleId == null ? null : articleId.toString();
    }

    private List<Map<String, Object>> buildBreadcrumbs(String moduleId,
                                                       String moduleTitle,
                                                       String parentId,
                                                       String parentTitle,
                                                       String articleId,
                                                       String articleTitle) {
        List<Map<String, Object>> breadcrumbs = new ArrayList<>();
        breadcrumbs.add(crumb(moduleId, moduleTitle));
        if (notBlank(parentId) && !Objects.equals(parentId, moduleId) && !Objects.equals(parentId, articleId)) {
            breadcrumbs.add(crumb(parentId, parentTitle));
        }
        breadcrumbs.add(crumb(articleId, articleTitle));
        return breadcrumbs;
    }

    private Map<String, Object> toArticleIndex(Map<String, Object> article) {
        LinkedHashMap<String, Object> index = new LinkedHashMap<>();
        index.put("id", article.get("id"));
        index.put("title", article.get("title"));
        index.put("subtitle", article.get("subtitle"));
        index.put("summary", article.get("summary"));
        index.put("moduleId", article.get("moduleId"));
        index.put("moduleTitle", article.get("moduleTitle"));
        index.put("parentId", article.get("parentId"));
        index.put("parentTitle", article.get("parentTitle"));
        index.put("difficulty", article.get("difficulty"));
        index.put("difficultyLabel", article.get("difficultyLabel"));
        index.put("readingTime", article.get("readingTime"));
        index.put("tags", article.get("tags"));
        return index;
    }

    private List<Map<String, String>> flattenMetrics(JsonNode node, String prefix) {
        List<Map<String, String>> items = new ArrayList<>();
        for (Map.Entry<String, JsonNode> field : iterableFields(node)) {
            String label = prefix + labelOf(field.getKey());
            JsonNode value = field.getValue();
            if (value == null || value.isNull() || value.isMissingNode()) {
                continue;
            }
            if (value.isValueNode()) {
                items.add(metric(label, value.asText()));
                continue;
            }
            List<String> scalarValues = scalarArray(value);
            if (!scalarValues.isEmpty()) {
                items.add(metric(label, String.join(" / ", scalarValues)));
                continue;
            }
            if (value.isObject()) {
                items.addAll(flattenMetrics(value, label + " · "));
            }
        }
        return items;
    }

    private boolean looksLikeComparisonTable(JsonNode node) {
        return node != null
                && node.isObject()
                && node.path("headers").isArray()
                && node.path("rows").isArray();
    }

    private boolean containsObject(JsonNode node) {
        for (JsonNode item : iterable(node)) {
            if (item.isObject()) {
                return true;
            }
        }
        return false;
    }

    private String resolvePageTemplate(String contentType, List<String> childTopicIds) {
        if ("module".equals(contentType)) {
            return "module";
        }
        if (!childTopicIds.isEmpty()) {
            return "section";
        }
        if ("diagram".equals(contentType)) {
            return "diagram";
        }
        if ("concept".equals(contentType)) {
            return "concept";
        }
        return "article";
    }

    private String difficultyLabel(String difficulty) {
        if (!notBlank(difficulty)) {
            return "阅读";
        }
        return DIFFICULTY_LABELS.getOrDefault(difficulty.toLowerCase(Locale.ROOT), "阅读");
    }

    private String labelOf(String rawKey) {
        String mapped = FIELD_LABELS.get(rawKey);
        if (mapped != null) {
            return mapped;
        }
        String spaced = rawKey.replaceAll("([a-z])([A-Z])", "$1 $2").replace('_', ' ');
        String[] parts = spaced.split("\\s+");
        return Arrays.stream(parts)
                .filter(PortalCarbonKnowledgeService::notBlank)
                .map(part -> part.substring(0, 1).toUpperCase(Locale.ROOT) + part.substring(1))
                .collect(Collectors.joining(" "));
    }

    private static Iterable<JsonNode> iterable(JsonNode node) {
        if (node == null || !node.isArray()) {
            return Collections::emptyIterator;
        }
        return node::elements;
    }

    private static Collection<Map.Entry<String, JsonNode>> iterableFields(JsonNode node) {
        if (node == null || !node.isObject()) {
            return List.of();
        }
        List<Map.Entry<String, JsonNode>> fields = new ArrayList<>();
        node.fields().forEachRemaining(fields::add);
        return fields;
    }

    private static String text(JsonNode node, String fieldName) {
        if (node == null) {
            return null;
        }
        JsonNode value = node.path(fieldName);
        return value.isMissingNode() || value.isNull() ? null : value.asText();
    }

    private static List<String> scalarArray(JsonNode node) {
        if (node == null || !node.isArray()) {
            return List.of();
        }
        List<String> values = new ArrayList<>();
        for (JsonNode item : iterable(node)) {
            if (item.isValueNode()) {
                String text = item.asText();
                if (notBlank(text)) {
                    values.add(text);
                }
            }
        }
        return values;
    }

    private static String joinScalarFields(JsonNode node) {
        List<String> fields = new ArrayList<>();
        for (Map.Entry<String, JsonNode> field : iterableFields(node)) {
            if (field.getValue().isValueNode() && notBlank(field.getValue().asText())) {
                fields.add(labelOfStatic(field.getKey()) + "：" + field.getValue().asText());
            }
        }
        return String.join("；", fields);
    }

    private static String labelOfStatic(String rawKey) {
        String mapped = FIELD_LABELS.get(rawKey);
        if (mapped != null) {
            return mapped;
        }
        String spaced = rawKey.replaceAll("([a-z])([A-Z])", "$1 $2").replace('_', ' ');
        return Arrays.stream(spaced.split("\\s+"))
                .filter(PortalCarbonKnowledgeService::notBlank)
                .map(part -> part.substring(0, 1).toUpperCase(Locale.ROOT) + part.substring(1))
                .collect(Collectors.joining(" "));
    }

    private static Map<String, Object> paragraphBlock(String id, String title, String text) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "paragraph");
        block.put("title", title);
        block.put("text", text);
        return block;
    }

    private static Map<String, Object> definitionBlock(String id, String title, String text) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "definition");
        block.put("title", title);
        block.put("text", text);
        return block;
    }

    private static Map<String, Object> calloutBlock(String id, String title, String text, String tone) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "callout");
        block.put("title", title);
        block.put("text", text);
        block.put("tone", tone);
        return block;
    }

    private static Map<String, Object> bulletListBlock(String id, String title, List<String> items) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "bullet_list");
        block.put("title", title);
        block.put("items", items);
        return block;
    }

    private static Map<String, Object> metricGridBlock(String id, String title, List<Map<String, String>> items) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "metric_grid");
        block.put("title", title);
        block.put("items", items);
        return block;
    }

    private static Map<String, Object> stepsBlock(String id, String title, List<Map<String, String>> items) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "steps");
        block.put("title", title);
        block.put("items", items);
        return block;
    }

    private static Map<String, Object> comparisonTableBlock(String id, String title, Map<String, Object> table) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "comparison_table");
        block.put("title", title);
        block.put("headers", table.get("headers"));
        block.put("rows", table.get("rows"));
        return block;
    }

    private static Map<String, Object> imageGalleryBlock(String id, String title, List<Map<String, Object>> images) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "image_gallery");
        block.put("title", title);
        block.put("images", images);
        return block;
    }

    private static Map<String, Object> sourceListBlock(String id, String title, List<Map<String, Object>> sources) {
        LinkedHashMap<String, Object> block = new LinkedHashMap<>();
        block.put("id", id);
        block.put("type", "source_list");
        block.put("title", title);
        block.put("items", sources);
        return block;
    }

    private static List<Map<String, Object>> anchorsFromBlocks(List<Map<String, Object>> blocks) {
        List<Map<String, Object>> anchors = new ArrayList<>();
        for (Map<String, Object> block : blocks) {
            String title = Objects.toString(block.get("title"), null);
            if (!notBlank(title)) {
                continue;
            }
            anchors.add(Map.of(
                    "id", Objects.toString(block.get("id"), ""),
                    "title", title
            ));
        }
        return anchors;
    }

    private static List<Map<String, Object>> defaultToolLinks(String title) {
        return List.of(
                toolLink("去碳排放计算器", "/userhome/calculate", "calculator"),
                toolLink("去 AI 智能助手", "/agent", "sparkles"),
                toolLink("去图谱查询", "/userhome/knowledge/entity", "network")
        );
    }

    private static Map<String, Object> toolLink(String label, String path, String icon) {
        LinkedHashMap<String, Object> tool = new LinkedHashMap<>();
        tool.put("label", label);
        tool.put("path", path);
        tool.put("icon", icon);
        return tool;
    }

    private static Map<String, Object> crumb(String id, String title) {
        LinkedHashMap<String, Object> crumb = new LinkedHashMap<>();
        crumb.put("id", id);
        crumb.put("title", title);
        return crumb;
    }

    private static Map<String, Object> sourceEntry(String label, String url, String note) {
        LinkedHashMap<String, Object> source = new LinkedHashMap<>();
        source.put("label", label);
        source.put("url", blankToNull(url));
        source.put("note", blankToNull(note));
        return source;
    }

    private static Map<String, String> metric(String label, String value) {
        LinkedHashMap<String, String> metric = new LinkedHashMap<>();
        metric.put("label", label);
        metric.put("value", value);
        return metric;
    }

    @SuppressWarnings("unchecked")
    private static List<String> castStringList(Object value) {
        if (!(value instanceof List<?> list)) {
            return List.of();
        }
        return list.stream().filter(Objects::nonNull).map(Object::toString).collect(Collectors.toList());
    }

    private static String firstNonBlank(String... values) {
        for (String value : values) {
            if (notBlank(value)) {
                return value;
            }
        }
        return null;
    }

    private static String blankToNull(String value) {
        return notBlank(value) ? value : null;
    }

    private static boolean notBlank(String value) {
        return value != null && !value.trim().isEmpty();
    }
}
