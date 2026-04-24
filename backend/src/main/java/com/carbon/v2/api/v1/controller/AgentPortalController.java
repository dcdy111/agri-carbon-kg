package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.AgentChatService;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;

import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * Agent 对话（同步），与前端 {@code sendToAgent} 约定一致。
 */
@RestController
public class AgentPortalController {

    private final AgentChatService agentChatService;

    public AgentPortalController(AgentChatService agentChatService) {
        this.agentChatService = agentChatService;
    }

    @PostMapping(value = {"/api/v1/agent/chat", "/agent/chat"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> chat(@RequestBody Map<String, Object> body) {
        String question = body.get("question") == null ? "" : String.valueOf(body.get("question"));
        @SuppressWarnings("unchecked")
        List<String> fileNames = (List<String>) body.get("fileNames");
        if (fileNames == null) {
            fileNames = Collections.emptyList();
        }
        return agentChatService.chat(question, fileNames);
    }
}
