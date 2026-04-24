package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.KgGraphGenerateService;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

/**
 * 知识图谱「从文本生成」：供用户端 / Agent 图谱页调用。
 */
@RestController
public class KnowledgeGraphGenerateController {

    private final KgGraphGenerateService kgGraphGenerateService;

    public KnowledgeGraphGenerateController(KgGraphGenerateService kgGraphGenerateService) {
        this.kgGraphGenerateService = kgGraphGenerateService;
    }

    @PostMapping(value = {"/api/v1/knowledge/graph/generate", "/knowledge/graph/generate"},
            consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> generate(@RequestBody Map<String, String> body) {
        String text = body == null ? "" : body.getOrDefault("text", "");
        String fileName = body == null ? "" : body.getOrDefault("fileName", "");
        return kgGraphGenerateService.buildGraphForText(text, fileName);
    }
}
