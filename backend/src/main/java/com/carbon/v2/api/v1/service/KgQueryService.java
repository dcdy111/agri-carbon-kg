package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.dto.GraphPathStep;
import com.carbon.v2.config.Neo4jProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class KgQueryService {

    private static final Logger log = LoggerFactory.getLogger(KgQueryService.class);

    private final Neo4jKgReadAdapter neo4jKgReadAdapter;
    private final LocalKgQueryService localKgQueryService;
    private final Neo4jProperties neo4jProperties;

    public KgQueryService(Neo4jKgReadAdapter neo4jKgReadAdapter,
                          LocalKgQueryService localKgQueryService,
                          Neo4jProperties neo4jProperties) {
        this.neo4jKgReadAdapter = neo4jKgReadAdapter;
        this.localKgQueryService = localKgQueryService;
        this.neo4jProperties = neo4jProperties;
    }

    public List<KgFact> searchFacts(String domain, String keyword) {
        if (keyword == null || keyword.trim().isEmpty()) {
            return List.of();
        }
        return useNeo4j() ? callNeo4jFacts(domain, keyword.trim()) : localKgQueryService.searchFacts(domain, keyword.trim());
    }

    public List<String> listEntityNames() {
        return useNeo4j() ? callNeo4jEntities() : localKgQueryService.listEntityNames();
    }

    public List<String> listRelationNames() {
        return useNeo4j() ? callNeo4jRelations() : localKgQueryService.listRelationNames();
    }

    public List<KgEdge> searchByEntity(String entity) {
        return useNeo4j() ? callNeo4jByEntity(entity) : localKgQueryService.searchByEntity(entity);
    }

    public List<KgEdge> searchByTriple(String e1, String rel, String e2) {
        String p1 = emptyToNull(e1);
        String p2 = emptyToNull(rel);
        String p3 = emptyToNull(e2);
        return useNeo4j() ? callNeo4jByTriple(p1, p2, p3) : localKgQueryService.searchByTriple(p1, p2, p3);
    }

    public List<KgEdge> allEdges() {
        return useNeo4j() ? callNeo4jAllEdges() : localKgQueryService.allEdges();
    }

    public List<GraphPathStep> shortestPath(String startEntity, String endEntity, String relationType) {
        return useNeo4j()
                ? callNeo4jShortestPath(startEntity, endEntity, relationType)
                : localKgQueryService.shortestPath(startEntity, endEntity, relationType);
    }

    public long countFacts() {
        return useNeo4j() ? callNeo4jCountFacts() : localKgQueryService.countFacts();
    }

    public List<Map<String, String>> edgesToRows(List<KgEdge> edges) {
        return edges.stream().map(e -> {
            Map<String, String> m = new LinkedHashMap<>();
            m.put("entity1", e.getEntity1());
            m.put("relation", e.getRelation());
            m.put("entity2", e.getEntity2());
            return m;
        }).collect(Collectors.toCollection(ArrayList::new));
    }

    private static String emptyToNull(String s) {
        return (s == null || s.isEmpty()) ? null : s;
    }

    private boolean useNeo4j() {
        return neo4jProperties.isEnabled() && neo4jKgReadAdapter.isAvailable();
    }

    private List<KgFact> callNeo4jFacts(String domain, String keyword) {
        try {
            return neo4jKgReadAdapter.searchFacts(domain, keyword);
        } catch (Exception e) {
            log.warn("Neo4j 查询事实失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.searchFacts(domain, keyword);
        }
    }

    private List<String> callNeo4jEntities() {
        try {
            return neo4jKgReadAdapter.listEntityNames();
        } catch (Exception e) {
            log.warn("Neo4j 查询实体列表失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.listEntityNames();
        }
    }

    private List<String> callNeo4jRelations() {
        try {
            return neo4jKgReadAdapter.listRelationNames();
        } catch (Exception e) {
            log.warn("Neo4j 查询关系列表失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.listRelationNames();
        }
    }

    private List<KgEdge> callNeo4jByEntity(String entity) {
        try {
            return neo4jKgReadAdapter.searchByEntity(entity);
        } catch (Exception e) {
            log.warn("Neo4j 实体关系查询失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.searchByEntity(entity);
        }
    }

    private List<KgEdge> callNeo4jByTriple(String e1, String rel, String e2) {
        try {
            return neo4jKgReadAdapter.searchByTriple(e1, rel, e2);
        } catch (Exception e) {
            log.warn("Neo4j 三元组查询失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.searchByTriple(e1, rel, e2);
        }
    }

    private List<KgEdge> callNeo4jAllEdges() {
        try {
            return neo4jKgReadAdapter.allEdges();
        } catch (Exception e) {
            log.warn("Neo4j 全量边查询失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.allEdges();
        }
    }

    private List<GraphPathStep> callNeo4jShortestPath(String startEntity, String endEntity, String relationType) {
        try {
            return neo4jKgReadAdapter.shortestPath(startEntity, endEntity, relationType);
        } catch (Exception e) {
            log.warn("Neo4j 最短路径查询失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.shortestPath(startEntity, endEntity, relationType);
        }
    }

    private long callNeo4jCountFacts() {
        try {
            return neo4jKgReadAdapter.countFacts();
        } catch (Exception e) {
            log.warn("Neo4j 事实计数失败，改用本地资源: {}", e.getMessage());
            return localKgQueryService.countFacts();
        }
    }
}
