package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Collectors;

/**
 * Agent 同步对话：与前端原 mock 规则一致，便于先联调后替换大模型。
 */
@Service
public class AgentChatService {

    private static final Pattern NUMBER_PATTERN = Pattern.compile("(\\d+(?:\\.\\d+)?)");

    public Map<String, Object> chat(String question, List<String> fileNames) {
        String q = question == null ? "" : question;
        String response = buildAnswer(q, fileNames);
        Map<String, Object> graph = buildGraph(q);
        Map<String, Object> calculation = buildCalculation(q);
        List<Map<String, Object>> evidence = buildEvidence(q);
        List<String> reasoningChain = buildReasoningChain(q, graph, calculation, evidence);
        List<Map<String, Object>> answerBlocks = buildAnswerBlocks(response, calculation, evidence);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("type", calculation.get("result") == null ? "qa" : "calculation");
        out.put("content", response);
        out.put("response", response);
        out.put("graph", graph);
        out.put("calculation", calculation);
        out.put("reasoning_chain", reasoningChain);
        out.put("evidence", evidence);
        out.put("answer_blocks", answerBlocks);
        out.put("graphData", graph.get("knowledge_graph"));
        out.put("reasoningChain", reasoningChain);
        return out;
    }

    private static String buildAnswer(String question, List<String> fileNames) {
        String base = answerByKeyword(question);
        if (fileNames != null && !fileNames.isEmpty()) {
            String names = fileNames.stream().filter(s -> s != null && !s.isEmpty()).collect(Collectors.joining("、"));
            if (!names.isEmpty()) {
                return "收到您上传的文件：" + names + "\n\n" + base;
            }
        }
        return base;
    }

    private static String answerByKeyword(String question) {
        if (question.contains("碳汇")) {
            return "农业碳汇是指通过农作物光合作用吸收二氧化碳的过程。农作物在生长过程中吸收大气中的二氧化碳，转化为有机碳储存在植物体内，从而减少大气中的温室气体浓度。";
        }
        if (question.contains("小麦")) {
            return "小麦是世界主要粮食作物之一，属于禾本科。小麦在生长过程中通过光合作用吸收二氧化碳，具有一定的碳汇能力。其碳汇量与种植面积、生长周期、管理方式等因素相关。";
        }
        if (question.contains("水稻")) {
            return "水稻是中国主要粮食作物，种植面积广泛。水稻田在生长季节吸收二氧化碳，但同时也会产生甲烷等温室气体。综合评估水稻的碳汇效应需要考虑碳吸收和碳排放的平衡。";
        }
        if (question.contains("计算") || question.contains("多少")) {
            return "碳汇计算需要具体的参数数据，包括作物类型、种植面积、生长周期、化肥使用量等。请提供详细的参数信息，系统将为您进行精确计算。";
        }
        return "感谢您的提问。农业碳汇是一个复杂的过程，涉及作物类型、种植管理、土壤条件等多方面因素。如需更详细的解答，请提供具体的问题描述。";
    }

    private static Map<String, Object> buildGraph(String question) {
        List<Map<String, Object>> nodes = new ArrayList<>();
        List<Map<String, Object>> links = new ArrayList<>();

        if (question.contains("水稻")) {
            nodes.add(node("水稻", "作物", 0, 40));
            nodes.add(node("CH4", "温室气体", 1, 30));
            nodes.add(node("碳汇", "概念", 2, 28));
            links.add(link("水稻", "碳汇", "形成"));
            links.add(link("水稻", "CH4", "排放"));
        } else if (question.contains("小麦")) {
            nodes.add(node("小麦", "作物", 0, 40));
            nodes.add(node("CO2", "温室气体", 1, 30));
            nodes.add(node("碳汇", "概念", 2, 28));
            links.add(link("小麦", "CO2", "吸收"));
            links.add(link("小麦", "碳汇", "形成"));
        } else if (question.contains("秸秆还田")) {
            nodes.add(node("秸秆还田", "措施", 0, 40));
            nodes.add(node("土壤有机碳", "土壤", 1, 30));
            nodes.add(node("碳汇", "概念", 2, 28));
            links.add(link("秸秆还田", "土壤有机碳", "提升"));
            links.add(link("秸秆还田", "碳汇", "增强"));
        } else if (question.contains("氮肥")) {
            nodes.add(node("氮肥", "肥料", 0, 40));
            nodes.add(node("N2O", "温室气体", 1, 30));
            nodes.add(node("碳源", "概念", 2, 28));
            links.add(link("氮肥", "N2O", "诱发"));
            links.add(link("氮肥", "碳源", "关联"));
        }

        if (nodes.isEmpty()) {
            return Collections.emptyMap();
        }

        Map<String, Object> kg = new LinkedHashMap<>();
        kg.put("nodes", nodes);
        kg.put("links", links);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("knowledge_graph", kg);
        out.put("summary", "基于当前问句抽取的核心实体关系");
        return out;
    }

    private static Map<String, Object> buildCalculation(String question) {
        Map<String, Object> out = new LinkedHashMap<>();
        if (!(question.contains("计算") || question.contains("多少"))) {
            out.put("result", null);
            return out;
        }

        Double areaMu = extractFirstNumber(question);
        if (areaMu == null || !question.contains("水稻")) {
            out.put("result", null);
            return out;
        }

        double estimatedSink = areaMu * 0.30;
        Map<String, Object> result = new LinkedHashMap<>();
        result.put("value", estimatedSink);
        result.put("unit", "tCO2e");
        result.put("formula", "面积(亩) × 0.30 tCO2e/亩");
        result.put("description", "演示版估算结果，用于前端结构化渲染联调");
        result.put("parameters", Map.of("面积", areaMu + " 亩", "默认系数", "0.30 tCO2e/亩"));
        out.put("result", result);
        return out;
    }

    private static List<Map<String, Object>> buildEvidence(String question) {
        List<Map<String, Object>> cards = new ArrayList<>();
        if (question.contains("水稻")) {
            cards.add(evidence("作物特性", "水稻在生长季节吸收 CO2，但稻田环境也可能产生 CH4。", "项目农业知识库", "实体知识"));
            cards.add(evidence("核算提醒", "评估水稻净碳效应时需要同时看碳吸收和甲烷排放。", "项目本体规则", "核算规则"));
        }
        if (question.contains("秸秆还田")) {
            cards.add(evidence("措施作用", "秸秆还田可提升土壤有机碳，是典型碳汇增强措施。", "项目本体规则", "措施关系"));
        }
        if (question.contains("氮肥")) {
            cards.add(evidence("排放关联", "氮肥投入通常与农田 N2O 排放相关。", "项目本体规则", "排放因子"));
        }
        if (question.contains("碳汇") && cards.isEmpty()) {
            cards.add(evidence("概念定义", "碳汇是吸收并储存二氧化碳的过程与机制。", "项目知识库", "定义"));
        }
        return cards;
    }

    private static List<String> buildReasoningChain(String question,
                                                    Map<String, Object> graph,
                                                    Map<String, Object> calculation,
                                                    List<Map<String, Object>> evidence) {
        List<String> steps = new ArrayList<>();
        steps.add("识别用户问题中的核心对象与意图，优先判断是知识问答还是带参数的估算请求。");
        if (!graph.isEmpty()) {
            steps.add("根据关键词抽取核心实体关系，并生成右侧可视化知识图谱。");
        }
        if (!evidence.isEmpty()) {
            steps.add("整理支撑回答的证据卡片，标注其作用类型与来源。");
        }
        if (calculation.get("result") != null) {
            steps.add("检测到可计算参数后生成结构化结果，供前端计算面板直接渲染。");
        }
        steps.add("整合自然语言回答、证据链与图谱结果，输出给前端统一渲染。");
        return steps;
    }

    private static List<Map<String, Object>> buildAnswerBlocks(String response,
                                                               Map<String, Object> calculation,
                                                               List<Map<String, Object>> evidence) {
        List<Map<String, Object>> blocks = new ArrayList<>();
        blocks.add(block("summary", "结论", response));
        if (calculation.get("result") != null) {
            @SuppressWarnings("unchecked")
            Map<String, Object> result = (Map<String, Object>) calculation.get("result");
            blocks.add(block("calculation", "计算结果", result.get("value") + " " + result.get("unit")));
        }
        if (!evidence.isEmpty()) {
            String evidenceText = evidence.stream()
                .map(item -> String.valueOf(item.get("title")))
                .collect(Collectors.joining("；"));
            blocks.add(block("evidence", "证据支撑", evidenceText));
        }
        return blocks;
    }

    private static Map<String, Object> node(String name, String entityType, int category, int symbolSize) {
        Map<String, Object> node = new LinkedHashMap<>();
        node.put("name", name);
        node.put("entityType", entityType);
        node.put("category", category);
        node.put("symbolSize", symbolSize);
        return node;
    }

    private static Map<String, Object> link(String source, String target, String label) {
        Map<String, Object> link = new LinkedHashMap<>();
        link.put("source", source);
        link.put("target", target);
        link.put("label", label);
        return link;
    }

    private static Map<String, Object> evidence(String title, String text, String source, String tag) {
        Map<String, Object> card = new LinkedHashMap<>();
        card.put("title", title);
        card.put("text", text);
        card.put("source", source);
        card.put("tag", tag);
        return card;
    }

    private static Map<String, Object> block(String type, String title, String content) {
        Map<String, Object> block = new LinkedHashMap<>();
        block.put("type", type);
        block.put("title", title);
        block.put("content", content);
        return block;
    }

    private static Double extractFirstNumber(String question) {
        Matcher matcher = NUMBER_PATTERN.matcher(question == null ? "" : question);
        if (!matcher.find()) {
            return null;
        }
        try {
            return Double.parseDouble(matcher.group(1));
        } catch (NumberFormatException ex) {
            return null;
        }
    }
}
