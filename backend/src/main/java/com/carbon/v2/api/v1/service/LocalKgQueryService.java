package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.dto.GraphPathStep;
import com.carbon.v2.api.v1.entity.KgEdge;
import com.carbon.v2.api.v1.entity.KgFact;
import com.fasterxml.jackson.core.type.TypeReference;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.core.io.ClassPathResource;
import org.springframework.core.io.Resource;
import org.springframework.stereotype.Service;

import java.io.InputStream;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.Deque;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.stream.Collectors;

@Service
public class LocalKgQueryService {

    private static final String FACT_RESOURCE = "graph_portal/kg_fact_import.json";
    private static final String EDGE_RESOURCE = "graph_portal/kg_edge_import.json";

    private final ObjectMapper objectMapper;
    private volatile Snapshot snapshot;

    public LocalKgQueryService(ObjectMapper objectMapper) {
        this.objectMapper = objectMapper;
    }

    public List<KgFact> searchFacts(String domain, String keyword) {
        if (isBlank(domain) || isBlank(keyword)) {
            return List.of();
        }
        String domainKey = domain.trim();
        String kw = keyword.trim().toLowerCase(Locale.ROOT);
        return data().facts.stream()
                .filter(f -> domainKey.equals(f.getDomain()))
                .filter(f -> containsIgnoreCase(f.getCname(), kw)
                        || containsIgnoreCase(f.getPname(), kw)
                        || containsIgnoreCase(f.getRship(), kw)
                        || containsIgnoreCase(f.getProperty(), kw))
                .sorted(Comparator.comparing(KgFact::getCname, Comparator.nullsLast(String::compareTo))
                        .thenComparing(KgFact::getPname, Comparator.nullsLast(String::compareTo)))
                .collect(Collectors.toList());
    }

    public List<String> listEntityNames() {
        return new ArrayList<>(data().entityNames);
    }

    public List<String> listRelationNames() {
        return new ArrayList<>(data().relationNames);
    }

    public List<KgEdge> searchByEntity(String entity) {
        if (isBlank(entity)) {
            return List.of();
        }
        String key = entity.trim();
        return data().edges.stream()
                .filter(e -> key.equals(e.getEntity1()) || key.equals(e.getEntity2()))
                .collect(Collectors.toList());
    }

    public List<KgEdge> searchByTriple(String e1, String rel, String e2) {
        String entity1 = blankToNull(e1);
        String relation = blankToNull(rel);
        String entity2 = blankToNull(e2);
        return data().edges.stream()
                .filter(edge -> entity1 == null || entity1.equals(edge.getEntity1()) || entity1.equals(edge.getEntity2()))
                .filter(edge -> entity2 == null || entity2.equals(edge.getEntity1()) || entity2.equals(edge.getEntity2()))
                .filter(edge -> relation == null || relation.equals(edge.getRelation()))
                .collect(Collectors.toList());
    }

    public List<KgEdge> allEdges() {
        return data().edges;
    }

    public List<GraphPathStep> shortestPath(String startEntity, String endEntity, String relationType) {
        String start = blankToNull(startEntity);
        String end = blankToNull(endEntity);
        String relation = blankToNull(relationType);
        if (start == null || end == null || start.equals(end)) {
            return List.of();
        }

        Snapshot current = data();
        Deque<String> queue = new ArrayDeque<>();
        Map<String, PrevStep> previous = new HashMap<>();
        queue.add(start);
        previous.put(start, null);

        while (!queue.isEmpty()) {
            String node = queue.removeFirst();
            if (node.equals(end)) {
                break;
            }
            for (KgEdge edge : current.adjacency.getOrDefault(node, List.of())) {
                if (relation != null && !relation.equals(edge.getRelation())) {
                    continue;
                }
                String next = node.equals(edge.getEntity1()) ? edge.getEntity2() : edge.getEntity1();
                if (previous.containsKey(next)) {
                    continue;
                }
                previous.put(next, new PrevStep(node, edge.getRelation()));
                queue.addLast(next);
            }
        }

        if (!previous.containsKey(end)) {
            return List.of();
        }

        List<GraphPathStep> path = new ArrayList<>();
        String cursor = end;
        while (!cursor.equals(start)) {
            PrevStep prev = previous.get(cursor);
            if (prev == null) {
                return List.of();
            }
            GraphPathStep step = new GraphPathStep();
            step.fromEntity = prev.node;
            step.toEntity = cursor;
            step.relation = prev.relation;
            path.add(step);
            cursor = prev.node;
        }
        java.util.Collections.reverse(path);
        return path;
    }

    public long countFacts() {
        return data().facts.size();
    }

    private Snapshot data() {
        Snapshot current = snapshot;
        if (current != null) {
            return current;
        }
        synchronized (this) {
            if (snapshot == null) {
                snapshot = loadSnapshot();
            }
            return snapshot;
        }
    }

    private Snapshot loadSnapshot() {
        try {
            List<KgFact> facts = readFacts();
            List<KgEdge> edges = readEdges();
            Set<String> entityNames = new LinkedHashSet<>();
            Set<String> relationNames = new LinkedHashSet<>();
            Map<String, List<KgEdge>> adjacency = new HashMap<>();

            for (KgFact fact : facts) {
                addIfPresent(entityNames, fact.getCname());
                addIfPresent(entityNames, fact.getPname());
                addIfPresent(relationNames, fact.getRship());
            }
            for (KgEdge edge : edges) {
                addIfPresent(entityNames, edge.getEntity1());
                addIfPresent(entityNames, edge.getEntity2());
                addIfPresent(relationNames, edge.getRelation());
                adjacency.computeIfAbsent(edge.getEntity1(), key -> new ArrayList<>()).add(edge);
                adjacency.computeIfAbsent(edge.getEntity2(), key -> new ArrayList<>()).add(edge);
            }

            return new Snapshot(
                    List.copyOf(facts),
                    List.copyOf(edges),
                    entityNames.stream().sorted().collect(Collectors.toCollection(LinkedHashSet::new)),
                    relationNames.stream().sorted().collect(Collectors.toCollection(LinkedHashSet::new)),
                    adjacency);
        } catch (Exception e) {
            throw new IllegalStateException("读取本地图谱资源失败: " + e.getMessage(), e);
        }
    }

    private List<KgFact> readFacts() throws Exception {
        Resource resource = new ClassPathResource(FACT_RESOURCE);
        try (InputStream inputStream = resource.getInputStream()) {
            List<FactRow> rows = objectMapper.readValue(inputStream, new TypeReference<List<FactRow>>() {});
            List<KgFact> facts = new ArrayList<>();
            long id = 1L;
            for (FactRow row : rows) {
                if (isBlank(row.cname) || isBlank(row.pname)) {
                    continue;
                }
                KgFact fact = new KgFact();
                fact.setId(id++);
                fact.setDomain(defaultString(row.domain));
                fact.setCname(row.cname.trim());
                fact.setRship(defaultString(row.rship));
                fact.setPname(row.pname.trim());
                fact.setProperty(defaultString(row.property));
                facts.add(fact);
            }
            return facts;
        }
    }

    private List<KgEdge> readEdges() throws Exception {
        Resource resource = new ClassPathResource(EDGE_RESOURCE);
        try (InputStream inputStream = resource.getInputStream()) {
            List<EdgeRow> rows = objectMapper.readValue(inputStream, new TypeReference<List<EdgeRow>>() {});
            List<KgEdge> edges = new ArrayList<>();
            long id = 1L;
            for (EdgeRow row : rows) {
                if (isBlank(row.entity1) || isBlank(row.entity2) || isBlank(row.relation)) {
                    continue;
                }
                KgEdge edge = new KgEdge();
                edge.setId(id++);
                edge.setEntity1(row.entity1.trim());
                edge.setEntity2(row.entity2.trim());
                edge.setRelation(row.relation.trim());
                edges.add(edge);
            }
            return edges;
        }
    }

    private static boolean containsIgnoreCase(String value, String keywordLowerCase) {
        return value != null && value.toLowerCase(Locale.ROOT).contains(keywordLowerCase);
    }

    private static void addIfPresent(Set<String> set, String value) {
        if (!isBlank(value)) {
            set.add(value.trim());
        }
    }

    private static String blankToNull(String value) {
        return isBlank(value) ? null : value.trim();
    }

    private static boolean isBlank(String value) {
        return value == null || value.trim().isEmpty();
    }

    private static String defaultString(String value) {
        return value == null ? "" : value.trim();
    }

    private static final class Snapshot {
        private final List<KgFact> facts;
        private final List<KgEdge> edges;
        private final Set<String> entityNames;
        private final Set<String> relationNames;
        private final Map<String, List<KgEdge>> adjacency;

        private Snapshot(List<KgFact> facts,
                         List<KgEdge> edges,
                         Set<String> entityNames,
                         Set<String> relationNames,
                         Map<String, List<KgEdge>> adjacency) {
            this.facts = facts;
            this.edges = edges;
            this.entityNames = entityNames;
            this.relationNames = relationNames;
            this.adjacency = adjacency;
        }
    }

    private static final class PrevStep {
        private final String node;
        private final String relation;

        private PrevStep(String node, String relation) {
            this.node = node;
            this.relation = relation;
        }
    }

    private static final class FactRow {
        public String domain;
        public String cname;
        public String rship;
        public String pname;
        public String property;
    }

    private static final class EdgeRow {
        public String entity1;
        public String relation;
        public String entity2;
    }
}
