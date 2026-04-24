package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.GraphPathService;
import com.carbon.v2.api.v1.service.KgQueryService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * 最短路径：响应 { success, data }，data 为 PathStep 数组。
 */
@RestController
public class GraphPathPortalController {

    private final KgQueryService kgQueryService;

    public GraphPathPortalController(KgQueryService kgQueryService) {
        this.kgQueryService = kgQueryService;
    }

    @GetMapping({"/api/v1/path/getEntityList", "/path/getEntityList"})
    public Map<String, Object> pathEntities() {
        return ok(kgQueryService.listEntityNames());
    }

    @GetMapping({"/api/v1/path/getRelationList", "/path/getRelationList"})
    public Map<String, Object> pathRelations() {
        return ok(kgQueryService.listRelationNames());
    }

    @GetMapping({"/api/v1/path/findShortestPath", "/path/findShortestPath"})
    public Map<String, Object> findShortestPath(
            @RequestParam("startEntity") String startEntity,
            @RequestParam("endEntity") String endEntity,
            @RequestParam(value = "relationType", required = false) String relationType) {
        List<GraphPathService.PathStep> steps = kgQueryService.shortestPath(startEntity, endEntity, relationType);
        List<Map<String, Object>> data = steps.stream().map(s -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("fromEntity", s.fromEntity);
            m.put("toEntity", s.toEntity);
            m.put("relation", s.relation);
            return m;
        }).collect(Collectors.toList());
        return ok(data);
    }

    private static Map<String, Object> ok(Object data) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("success", true);
        m.put("data", data);
        return m;
    }
}
