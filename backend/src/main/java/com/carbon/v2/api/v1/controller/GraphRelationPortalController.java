package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.service.KgQueryService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 关系查询：响应 { success, data, message? }。
 */
@RestController
public class GraphRelationPortalController {

    private final KgQueryService kgQueryService;

    public GraphRelationPortalController(KgQueryService kgQueryService) {
        this.kgQueryService = kgQueryService;
    }

    @GetMapping({"/api/v1/relation/getEntityList", "/relation/getEntityList"})
    public Map<String, Object> relationEntities() {
        List<String> list = kgQueryService.listEntityNames();
        return ok(list);
    }

    @GetMapping({"/api/v1/relation/getRelationList", "/relation/getRelationList"})
    public Map<String, Object> relationTypes() {
        List<String> list = kgQueryService.listRelationNames();
        return ok(list);
    }

    @GetMapping({"/api/v1/relation/searchByEntity", "/relation/searchByEntity"})
    public Map<String, Object> searchByEntity(@RequestParam("entity") String entity) {
        List<KgEdge> edges = kgQueryService.searchByEntity(entity);
        return ok(kgQueryService.edgesToRows(edges));
    }

    @GetMapping({"/api/v1/relation/searchByRelation", "/relation/searchByRelation"})
    public Map<String, Object> searchByRelation(@RequestParam(value = "entity1", required = false) String entity1,
                                                @RequestParam(value = "relation", required = false) String relation,
                                                @RequestParam(value = "entity2", required = false) String entity2) {
        List<KgEdge> edges = kgQueryService.searchByTriple(entity1, relation, entity2);
        return ok(kgQueryService.edgesToRows(edges));
    }

    private static Map<String, Object> ok(Object data) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("success", true);
        m.put("data", data);
        return m;
    }
}
