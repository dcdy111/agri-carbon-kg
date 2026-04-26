package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.AgentChatService;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;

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
        return agentChatService.chat(body);
    }

    @GetMapping(value = {"/api/v1/agent/history", "/agent/history"})
    public Map<String, Object> history(@RequestParam("session_id") String sessionId) {
        return agentChatService.history(sessionId);
    }

    @GetMapping(value = {"/api/v1/agent/sessions", "/agent/sessions"})
    public Map<String, Object> sessions(@RequestParam("user_key") String userKey) {
        return agentChatService.sessions(userKey);
    }

    @PostMapping(value = {"/api/v1/agent/session", "/agent/session"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> saveSession(@RequestBody Map<String, Object> body) {
        return agentChatService.saveSession(body);
    }

    @PostMapping(value = {"/api/v1/agent/session/delete", "/agent/session/delete"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> deleteSession(@RequestBody Map<String, Object> body) {
        return agentChatService.deleteSession(body);
    }

    @GetMapping(value = {"/api/v1/agent/operators", "/agent/operators"})
    public Map<String, Object> operators() {
        return agentChatService.operators();
    }

    @PostMapping(value = {"/api/v1/agent/calculate", "/agent/calculate"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> calculate(@RequestBody Map<String, Object> body) {
        return agentChatService.calculate(body);
    }
}
