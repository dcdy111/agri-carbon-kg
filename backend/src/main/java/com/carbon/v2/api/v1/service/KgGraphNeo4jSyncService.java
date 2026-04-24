package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.mapper.KgEdgeMapper;
import com.carbon.v2.api.v1.mapper.KgFactMapper;
import com.carbon.v2.config.Neo4jProperties;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Session;
import org.neo4j.driver.SessionConfig;
import org.neo4j.driver.Values;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 将 MySQL {@code kg_edge}、{@code kg_fact} 全量投影到 Neo4j（{@code :KgEntity}、{@code :KG_EDGE}、{@code :KG_FACT}）。
 */
@Service
@ConditionalOnBean(Driver.class)
public class KgGraphNeo4jSyncService {

    private static final Logger log = LoggerFactory.getLogger(KgGraphNeo4jSyncService.class);

    private final Driver driver;
    private final Neo4jProperties neo4jProperties;
    private final KgEdgeMapper kgEdgeMapper;
    private final KgFactMapper kgFactMapper;

    public KgGraphNeo4jSyncService(Driver driver,
                                   Neo4jProperties neo4jProperties,
                                   KgEdgeMapper kgEdgeMapper,
                                   KgFactMapper kgFactMapper) {
        this.driver = driver;
        this.neo4jProperties = neo4jProperties;
        this.kgEdgeMapper = kgEdgeMapper;
        this.kgFactMapper = kgFactMapper;
    }

    /**
     * 清空图内 {@code KgEntity} 子图后重建。
     *
     * @return 同步统计
     */
    public Map<String, Object> syncFull() {
        List<KgEdge> edges = kgEdgeMapper.findAll();
        List<KgFact> facts = kgFactMapper.findAll();
        Map<String, Object> out = new LinkedHashMap<>();

        try (Session session = openSession()) {
            session.executeWrite(tx -> {
                tx.run("MATCH (n:KgEntity) DETACH DELETE n");
                for (KgEdge e : edges) {
                    if (e.getEntity1() == null || e.getEntity2() == null || e.getRelation() == null) {
                        continue;
                    }
                    tx.run(
                            "MERGE (a:KgEntity {name: $e1}) "
                                    + "MERGE (b:KgEntity {name: $e2}) "
                                    + "MERGE (a)-[r:KG_EDGE]->(b) SET r.mysqlId = $id, r.rel = $rel",
                            Values.parameters(
                                    "e1", e.getEntity1().trim(),
                                    "e2", e.getEntity2().trim(),
                                    "id", e.getId() != null ? e.getId() : 0L,
                                    "rel", e.getRelation().trim()));
                }
                for (KgFact f : facts) {
                    if (f.getCname() == null || f.getPname() == null) {
                        continue;
                    }
                    String rship = f.getRship() != null ? f.getRship() : "";
                    String prop = f.getProperty() != null ? f.getProperty() : "";
                    String domain = f.getDomain() != null ? f.getDomain() : "";
                    tx.run(
                            "MERGE (a:KgEntity {name: $cname}) MERGE (b:KgEntity {name: $pname}) "
                                    + "MERGE (a)-[r:KG_FACT]->(b) SET r.mysqlId = $id, r.domain = $domain, "
                                    + "r.rship = $rship, r.property = $prop",
                            Values.parameters(
                                    "cname", f.getCname().trim(),
                                    "pname", f.getPname().trim(),
                                    "id", f.getId() != null ? f.getId() : 0L,
                                    "domain", domain,
                                    "rship", rship,
                                    "prop", prop));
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
        out.put("edgeRows", edges.size());
        out.put("factRows", facts.size());
        log.info("Neo4j 知识图谱同步完成: kg_edge={}, kg_fact={}", edges.size(), facts.size());
        return out;
    }

    private Session openSession() {
        return driver.session(SessionConfig.builder()
                .withDatabase(neo4jProperties.getDatabase())
                .build());
    }
}
