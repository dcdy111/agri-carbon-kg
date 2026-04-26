package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.dto.GraphPathStep;
import com.carbon.v2.config.Neo4jProperties;
import org.neo4j.driver.Driver;
import org.neo4j.driver.Record;
import org.neo4j.driver.Result;
import org.neo4j.driver.Session;
import org.neo4j.driver.SessionConfig;
import org.neo4j.driver.Values;
import org.neo4j.driver.types.Node;
import org.neo4j.driver.types.Path;
import org.neo4j.driver.types.Relationship;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;

import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * 从 Neo4j 读取知识图谱；与 {@link KgQueryService} 返回结构对齐，便于前端无感切换。
 */
@Component
public class Neo4jKgReadAdapter {

    private static final Logger log = LoggerFactory.getLogger(Neo4jKgReadAdapter.class);

    private final Driver driver;
    private final Neo4jProperties props;

    public Neo4jKgReadAdapter(Driver driver, Neo4jProperties props) {
        this.driver = driver;
        this.props = props;
    }

    public boolean isAvailable() {
        try {
            driver.verifyConnectivity();
            return true;
        } catch (Exception e) {
            log.debug("Neo4j 不可用: {}", e.getMessage());
            return false;
        }
    }

    private Session session() {
        return driver.session(SessionConfig.builder().withDatabase(props.getDatabase()).build());
    }

    private static String relLabel(Relationship r) {
        String v = r.get("rel").isNull() ? null : r.get("rel").asString(null);
        if (v != null && !v.isEmpty()) {
            return v;
        }
        v = r.get("rship").isNull() ? null : r.get("rship").asString(null);
        if (v != null && !v.isEmpty()) {
            return v;
        }
        return r.type();
    }

    public List<KgFact> searchFacts(String domain, String keyword) {
        if (domain == null || domain.isBlank() || keyword == null || keyword.isBlank()) {
            return List.of();
        }
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (a:KgEntity)-[r:KG_FACT]->(b:KgEntity) "
                            + "WHERE r.domain = $domain "
                            + "AND (a.name CONTAINS $kw OR b.name CONTAINS $kw "
                            + "OR coalesce(r.property, '') CONTAINS $kw OR coalesce(r.rship, '') CONTAINS $kw) "
                            + "RETURN coalesce(r.mysqlId, id(r)) AS mid, r.domain AS domain, "
                            + "a.name AS cname, coalesce(r.rship, type(r)) AS rship, b.name AS pname, "
                            + "coalesce(r.property, '') AS property "
                            + "ORDER BY cname, pname",
                    Values.parameters("domain", domain.trim(), "kw", keyword.trim()));
            List<KgFact> out = new ArrayList<>();
            while (res.hasNext()) {
                Record rec = res.next();
                KgFact fact = new KgFact();
                fact.setId(rec.get("mid").asLong());
                fact.setDomain(rec.get("domain").asString(""));
                fact.setCname(rec.get("cname").asString());
                fact.setRship(rec.get("rship").asString());
                fact.setPname(rec.get("pname").asString());
                fact.setProperty(rec.get("property").asString(""));
                out.add(fact);
            }
            return out;
        }
    }

    public List<KgEdge> searchByEntity(String entity) {
        if (entity == null || entity.isEmpty()) {
            return List.of();
        }
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (a:KgEntity)-[r:KG_EDGE]->(b:KgEntity) "
                            + "WHERE a.name = $e OR b.name = $e "
                            + "RETURN a.name AS e1, coalesce(r.rel, r.rship, type(r)) AS rel, b.name AS e2, "
                            + "coalesce(r.mysqlId, id(r)) AS mid",
                    Values.parameters("e", entity.trim()));
            List<KgEdge> out = new ArrayList<>();
            while (res.hasNext()) {
                Record rec = res.next();
                out.add(toEdge(rec.get("e1").asString(), rec.get("rel").asString(), rec.get("e2").asString(),
                        rec.get("mid").asLong()));
            }
            return out;
        }
    }

    public List<KgEdge> searchByTriple(String e1, String rel, String e2) {
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (a:KgEntity)-[r:KG_EDGE]->(b:KgEntity) "
                            + "WHERE ($e1 IS NULL OR a.name = $e1 OR b.name = $e1) "
                            + "AND ($e2 IS NULL OR a.name = $e2 OR b.name = $e2) "
                            + "AND ($rel IS NULL OR $rel = '' OR coalesce(r.rel, type(r)) = $rel) "
                            + "RETURN a.name AS e1, coalesce(r.rel, r.rship, type(r)) AS rel, b.name AS e2, "
                            + "coalesce(r.mysqlId, id(r)) AS mid",
                    Values.parameters(
                            "e1", e1,
                            "e2", e2,
                            "rel", rel == null ? null : rel));
            List<KgEdge> out = new ArrayList<>();
            while (res.hasNext()) {
                Record rec = res.next();
                out.add(toEdge(rec.get("e1").asString(), rec.get("rel").asString(), rec.get("e2").asString(),
                        rec.get("mid").asLong()));
            }
            return out;
        }
    }

    public List<KgEdge> allEdges() {
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (a:KgEntity)-[r:KG_EDGE]->(b:KgEntity) "
                            + "RETURN a.name AS e1, coalesce(r.rel, r.rship, type(r)) AS rel, b.name AS e2, "
                            + "coalesce(r.mysqlId, id(r)) AS mid");
            List<KgEdge> out = new ArrayList<>();
            while (res.hasNext()) {
                Record rec = res.next();
                out.add(toEdge(rec.get("e1").asString(), rec.get("rel").asString(), rec.get("e2").asString(),
                        rec.get("mid").asLong()));
            }
            return out;
        }
    }

    public List<String> listEntityNames() {
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (a:KgEntity)-[:KG_EDGE]->(b:KgEntity) "
                            + "WITH collect(DISTINCT a.name) + collect(DISTINCT b.name) AS names "
                            + "UNWIND names AS name RETURN DISTINCT name ORDER BY name");
            List<String> out = new ArrayList<>();
            while (res.hasNext()) {
                out.add(res.next().get("name").asString());
            }
            return out;
        }
    }

    public List<String> listRelationNames() {
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH ()-[r:KG_EDGE]->() "
                            + "RETURN DISTINCT coalesce(r.rel, r.rship, type(r)) AS rel ORDER BY rel");
            Set<String> set = new LinkedHashSet<>();
            while (res.hasNext()) {
                set.add(res.next().get("rel").asString());
            }
            return new ArrayList<>(set);
        }
    }

    /**
     * 无向最短路径；关系过滤匹配存储的 rel/rship 字符串。
     */
    public List<GraphPathStep> shortestPath(String start, String end, String relationFilter) {
        if (start == null || end == null || start.isEmpty() || end.isEmpty()) {
            return List.of();
        }
        if (start.equals(end)) {
            return List.of();
        }
        String rel = (relationFilter == null || relationFilter.isEmpty()) ? null : relationFilter;
        try (Session s = session()) {
            Result res = s.run(
                    "MATCH (s:KgEntity {name: $start}), (t:KgEntity {name: $end}) "
                            + "MATCH p = shortestPath((s)-[:KG_EDGE*..25]-(t)) "
                            + "WHERE s <> t AND ($rel IS NULL OR ALL(rr IN relationships(p) "
                            + "WHERE coalesce(rr.rel, type(rr)) = $rel)) "
                            + "RETURN p LIMIT 1",
                    Values.parameters("start", start.trim(), "end", end.trim(), "rel", rel));
            if (!res.hasNext()) {
                return List.of();
            }
            Path path = res.next().get("p").asPath();
            List<GraphPathStep> steps = new ArrayList<>();
            List<Node> nodes = new ArrayList<>();
            path.nodes().forEach(nodes::add);
            List<Relationship> rels = new ArrayList<>();
            path.relationships().forEach(rels::add);
            for (int i = 0; i < rels.size(); i++) {
                GraphPathStep st = new GraphPathStep();
                st.fromEntity = nodes.get(i).get("name").asString();
                st.toEntity = nodes.get(i + 1).get("name").asString();
                st.relation = relLabel(rels.get(i));
                steps.add(st);
            }
            return steps;
        }
    }

    public long countFacts() {
        try (Session s = session()) {
            Record record = s.run("MATCH ()-[r:KG_FACT]->() RETURN count(r) AS total").single();
            return record.get("total").asLong(0L);
        }
    }

    private static KgEdge toEdge(String e1, String relation, String e2, long mid) {
        KgEdge e = new KgEdge();
        e.setEntity1(e1);
        e.setRelation(relation);
        e.setEntity2(e2);
        e.setId(mid);
        return e;
    }
}
