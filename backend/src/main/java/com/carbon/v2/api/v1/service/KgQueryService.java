package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.mapper.KgEdgeMapper;
import com.carbon.v2.api.v1.mapper.KgFactMapper;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class KgQueryService {

    private static final Logger log = LoggerFactory.getLogger(KgQueryService.class);

    private final KgFactMapper kgFactMapper;
    private final KgEdgeMapper kgEdgeMapper;
    private final GraphPathService graphPathService;
    private final ObjectProvider<Neo4jKgReadAdapter> neo4jReadProvider;

    public KgQueryService(KgFactMapper kgFactMapper,
                          KgEdgeMapper kgEdgeMapper,
                          GraphPathService graphPathService,
                          ObjectProvider<Neo4jKgReadAdapter> neo4jReadProvider) {
        this.kgFactMapper = kgFactMapper;
        this.kgEdgeMapper = kgEdgeMapper;
        this.graphPathService = graphPathService;
        this.neo4jReadProvider = neo4jReadProvider;
    }

    public List<KgFact> searchFacts(String domain, String keyword) {
        if (keyword == null || keyword.trim().isEmpty()) {
            return List.of();
        }
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.searchFacts(domain, keyword.trim());
            } catch (Exception e) {
                log.warn("Neo4j searchFacts 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgFactMapper.searchByKeyword(domain, keyword.trim());
    }

    public List<String> listEntityNames() {
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.listEntityNames();
            } catch (Exception e) {
                log.warn("Neo4j listEntityNames 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgEdgeMapper.listEntityNames();
    }

    public List<String> listRelationNames() {
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.listRelationNames();
            } catch (Exception e) {
                log.warn("Neo4j listRelationNames 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgEdgeMapper.listRelationNames();
    }

    public List<KgEdge> searchByEntity(String entity) {
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.searchByEntity(entity);
            } catch (Exception e) {
                log.warn("Neo4j searchByEntity 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgEdgeMapper.searchByEntity(entity);
    }

    public List<KgEdge> searchByTriple(String e1, String rel, String e2) {
        String p1 = emptyToNull(e1);
        String p2 = emptyToNull(rel);
        String p3 = emptyToNull(e2);
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.searchByTriple(p1, p2, p3);
            } catch (Exception e) {
                log.warn("Neo4j searchByTriple 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgEdgeMapper.searchByTriple(p1, p2, p3);
    }

    public List<KgEdge> allEdges() {
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.allEdges();
            } catch (Exception e) {
                log.warn("Neo4j allEdges 失败，回退 MySQL: {}", e.getMessage());
            }
        }
        return kgEdgeMapper.findAll();
    }

    /**
     * 最短路径：Neo4j 可用时在库内计算，否则使用 MySQL 全量边 + 内存 BFS。
     */
    public List<GraphPathService.PathStep> shortestPath(String startEntity, String endEntity, String relationType) {
        Neo4jKgReadAdapter neo = neo4jReadProvider.getIfAvailable();
        if (neo != null && neo.isAvailable()) {
            try {
                return neo.shortestPath(startEntity, endEntity, relationType);
            } catch (Exception e) {
                log.warn("Neo4j shortestPath 失败，回退内存 BFS: {}", e.getMessage());
            }
        }
        return graphPathService.shortestPath(kgEdgeMapper.findAll(), startEntity, endEntity, relationType);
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
}
