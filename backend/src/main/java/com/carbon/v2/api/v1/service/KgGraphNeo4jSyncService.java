package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.mapper.KgEdgeMapper;
import com.carbon.v2.api.v1.mapper.KgFactMapper;
import com.carbon.v2.config.Neo4jProperties;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Session;
import org.neo4j.driver.SessionConfig;
import org.neo4j.driver.TransactionContext;
import org.neo4j.driver.Values;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 将“知识服务”三页使用的 graph_portal 数据集投影到 Neo4j。
 * 若资源目录不存在，再回退旧的 MySQL kg_edge / kg_fact。
 */
@Service
public class KgGraphNeo4jSyncService {

    private static final Logger log = LoggerFactory.getLogger(KgGraphNeo4jSyncService.class);
    private static final String FACT_RESOURCE = "graph_portal/kg_fact_import.json";
    private static final String EDGE_RESOURCE = "graph_portal/kg_edge_import.json";

    private final Driver driver;
    private final Neo4jProperties neo4jProperties;
    private final KgEdgeMapper kgEdgeMapper;
    private final KgFactMapper kgFactMapper;
    private final ObjectMapper objectMapper;

    public KgGraphNeo4jSyncService(Driver driver,
                                   Neo4jProperties neo4jProperties,
                                   KgEdgeMapper kgEdgeMapper,
                                   KgFactMapper kgFactMapper,
                                   ObjectMapper objectMapper) {
        this.driver = driver;
        this.neo4jProperties = neo4jProperties;
        this.kgEdgeMapper = kgEdgeMapper;
        this.kgFactMapper = kgFactMapper;
        this.objectMapper = objectMapper;
    }

    public Map<String, Object> syncFull() {
        SyncPayload payload = loadSyncPayload();
        Map<String, Object> out = new LinkedHashMap<>();

        try (Session session = openSession()) {
            session.executeWrite(tx -> {
                tx.run("MATCH (n:KgEntity) DETACH DELETE n");
                for (PortalEdgeRow edge : payload.edgeRows) {
                    mergeEdge(tx, edge);
                }
                for (PortalFactRow fact : payload.factRows) {
                    mergeFact(tx, fact);
                }
                return null;
            });
            try {
                session.run("CREATE INDEX kg_entity_name IF NOT EXISTS FOR (n:KgEntity) ON (n.name)");
            } catch (Exception ex) {
                log.debug("Neo4j index create skipped: {}", ex.getMessage());
            }
        }

        out.put("ok", true);
        out.put("source", payload.source);
        out.put("edgeRows", payload.edgeRows.size());
        out.put("factRows", payload.factRows.size());
        log.info("Neo4j 图谱同步完成: source={}, kg_edge={}, kg_fact={}",
                payload.source, payload.edgeRows.size(), payload.factRows.size());
        return out;
    }

    private void mergeEdge(TransactionContext tx, PortalEdgeRow edge) {
        String entity1 = clean(edge.entity1);
        String entity2 = clean(edge.entity2);
        String relation = clean(edge.relation);
        if (entity1 == null || entity2 == null || relation == null) {
            return;
        }
        tx.run(
                "MERGE (a:KgEntity {name: $e1}) "
                        + "MERGE (b:KgEntity {name: $e2}) "
                        + "MERGE (a)-[r:KG_EDGE {key: $key}]->(b) "
                        + "SET r.rel = $rel, r.domain = $domain, r.source = $source, r.description = $description",
                Values.parameters(
                        "e1", entity1,
                        "e2", entity2,
                        "key", tripleKey(entity1, relation, entity2),
                        "rel", relation,
                        "domain", defaultString(edge.domain),
                        "source", defaultString(edge.source),
                        "description", defaultString(edge.description)));
    }

    private void mergeFact(TransactionContext tx, PortalFactRow fact) {
        String cname = clean(fact.cname);
        String pname = clean(fact.pname);
        if (cname == null || pname == null) {
            return;
        }
        String rship = defaultString(clean(fact.rship));
        String domain = defaultString(clean(fact.domain));
        tx.run(
                "MERGE (a:KgEntity {name: $cname}) "
                        + "MERGE (b:KgEntity {name: $pname}) "
                        + "MERGE (a)-[r:KG_FACT {key: $key}]->(b) "
                        + "SET r.domain = $domain, r.rship = $rship, r.property = $property, r.source = $source",
                Values.parameters(
                        "cname", cname,
                        "pname", pname,
                        "key", factKey(domain, cname, rship, pname),
                        "domain", domain,
                        "rship", rship,
                        "property", defaultString(clean(fact.property)),
                        "source", defaultString(clean(fact.source))));
    }

    private SyncPayload loadSyncPayload() {
        try {
            Resource factResource = new ClassPathResource(FACT_RESOURCE);
            Resource edgeResource = new ClassPathResource(EDGE_RESOURCE);
            if (factResource.exists() && edgeResource.exists()) {
                List<PortalFactRow> facts = readList(factResource, new TypeReference<List<PortalFactRow>>() {
                });
                List<PortalEdgeRow> edges = readList(edgeResource, new TypeReference<List<PortalEdgeRow>>() {
                });
                if (!facts.isEmpty() || !edges.isEmpty()) {
                    return new SyncPayload("graph_portal_resource", edges, facts);
                }
            }
        } catch (Exception e) {
            log.warn("读取 graph_portal 资源失败，回退 MySQL: {}", e.getMessage());
        }

        List<PortalEdgeRow> edges = new ArrayList<>();
        for (KgEdge row : kgEdgeMapper.findAll()) {
            PortalEdgeRow edge = new PortalEdgeRow();
            edge.entity1 = row.getEntity1();
            edge.entity2 = row.getEntity2();
            edge.relation = row.getRelation();
            edge.source = "mysql/kg_edge";
            edge.domain = "";
            edge.description = "";
            edges.add(edge);
        }

        List<PortalFactRow> facts = new ArrayList<>();
        for (KgFact row : kgFactMapper.findAll()) {
            PortalFactRow fact = new PortalFactRow();
            fact.domain = row.getDomain();
            fact.cname = row.getCname();
            fact.rship = row.getRship();
            fact.pname = row.getPname();
            fact.property = row.getProperty();
            fact.source = "mysql/kg_fact";
            facts.add(fact);
        }
        return new SyncPayload("mysql_fallback", edges, facts);
    }

    private <T> T readList(Resource resource, TypeReference<T> typeReference) throws Exception {
        try (InputStream inputStream = resource.getInputStream()) {
            return objectMapper.readValue(inputStream, typeReference);
        }
    }

    private Session openSession() {
        return driver.session(SessionConfig.builder()
                .withDatabase(neo4jProperties.getDatabase())
                .build());
    }

    private static String clean(String value) {
        if (value == null) {
            return null;
        }
        String trimmed = value.trim();
        return trimmed.isEmpty() ? null : trimmed;
    }

    private static String defaultString(String value) {
        return value == null ? "" : value;
    }

    private static String tripleKey(String entity1, String relation, String entity2) {
        return entity1 + "||" + relation + "||" + entity2;
    }

    private static String factKey(String domain, String cname, String rship, String pname) {
        return domain + "||" + cname + "||" + rship + "||" + pname;
    }

    private static final class SyncPayload {
        private final String source;
        private final List<PortalEdgeRow> edgeRows;
        private final List<PortalFactRow> factRows;

        private SyncPayload(String source, List<PortalEdgeRow> edgeRows, List<PortalFactRow> factRows) {
            this.source = source;
            this.edgeRows = edgeRows;
            this.factRows = factRows;
        }
    }

    private static final class PortalEdgeRow {
        public String entity1;
        public String relation;
        public String entity2;
        public String source;
        public String domain;
        public String description;
    }

    private static final class PortalFactRow {
        public String domain;
        public String cname;
        public String rship;
        public String pname;
        public String property;
        public String source;
    }
}
