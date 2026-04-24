package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import org.springframework.stereotype.Service;

import java.util.*;

/**
 * 无向图上的最短路径（关系类型可选过滤）。
 */
@Service
public class GraphPathService {

    public List<PathStep> shortestPath(List<KgEdge> edges, String start, String end, String relationFilter) {
        if (start == null || end == null || start.isEmpty() || end.isEmpty()) {
            return Collections.emptyList();
        }
        if (start.equals(end)) {
            return Collections.emptyList();
        }

        Map<String, Set<String>> adj = new HashMap<>();

        for (KgEdge e : edges) {
            if (relationFilter != null && !relationFilter.isEmpty()
                    && !relationFilter.equals(e.getRelation())) {
                continue;
            }
            String a = e.getEntity1();
            String b = e.getEntity2();
            adj.computeIfAbsent(a, k -> new HashSet<>()).add(b);
            adj.computeIfAbsent(b, k -> new HashSet<>()).add(a);
        }

        if (!adj.containsKey(start) || !adj.containsKey(end)) {
            return Collections.emptyList();
        }

        Queue<String> q = new ArrayDeque<>();
        Map<String, String> parent = new HashMap<>();
        Map<String, RelPair> edgeToChild = new HashMap<>();
        q.add(start);
        parent.put(start, null);

        while (!q.isEmpty()) {
            String cur = q.poll();
            if (cur.equals(end)) {
                break;
            }
            for (String nb : adj.getOrDefault(cur, Collections.emptySet())) {
                if (parent.containsKey(nb)) {
                    continue;
                }
                String rel = findRelation(edges, cur, nb, relationFilter);
                parent.put(nb, cur);
                edgeToChild.put(nb, new RelPair(cur, rel));
                q.add(nb);
            }
        }

        if (!parent.containsKey(end)) {
            return Collections.emptyList();
        }

        LinkedList<String> nodes = new LinkedList<>();
        String x = end;
        while (x != null) {
            nodes.addFirst(x);
            x = parent.get(x);
        }

        List<PathStep> steps = new ArrayList<>();
        for (int i = 0; i < nodes.size() - 1; i++) {
            String from = nodes.get(i);
            String to = nodes.get(i + 1);
            RelPair rp = edgeToChild.get(to);
            PathStep s = new PathStep();
            s.fromEntity = from;
            s.toEntity = to;
            s.relation = rp != null ? rp.relation : "";
            steps.add(s);
        }
        return steps;
    }

    private static String findRelation(List<KgEdge> edges, String a, String b, String relationFilter) {
        for (KgEdge e : edges) {
            if (relationFilter != null && !relationFilter.isEmpty()
                    && !relationFilter.equals(e.getRelation())) {
                continue;
            }
            if ((e.getEntity1().equals(a) && e.getEntity2().equals(b))
                    || (e.getEntity1().equals(b) && e.getEntity2().equals(a))) {
                return e.getRelation();
            }
        }
        return "";
    }

    private static final class RelPair {
        final String from;
        final String relation;

        RelPair(String from, String relation) {
            this.from = from;
            this.relation = relation;
        }
    }

    public static class PathStep {
        public String fromEntity;
        public String toEntity;
        public String relation;
    }
}
