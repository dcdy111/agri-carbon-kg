package com.carbon.v2.api.v1.service;

import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Agent 同步对话：与前端原 mock 规则一致，便于先联调后替换大模型。
 */
@Service
public class AgentChatService {

    public Map<String, Object> chat(String question, List<String> fileNames) {
        String q = question == null ? "" : question;
        String content = buildAnswer(q, fileNames);
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("type", "qa");
        out.put("content", content);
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
}
