package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.KgEdge;
import org.springframework.stereotype.Service;

import java.util.*;
import java.util.stream.Collectors;

/**
 * 根据段落文本从 kg_edge 中抽取相关子图，供 ECharts graph 使用。
 */
@Service
public class KgGraphGenerateService {

    private static final Set<String> CROP_HINTS = new LinkedHashSet<>(Arrays.asList(
            "水稻", "小麦", "玉米", "大豆", "稻田", "旱地", "谷物", "豆类", "碳汇", "碳排放", "秸秆", "化肥", "土壤"));

    private final KgQueryService kgQueryService;

    public KgGraphGenerateService(KgQueryService kgQueryService) {
        this.kgQueryService = kgQueryService;
    }

    public Map<String, Object> buildGraphForText(String text, String fileName) {
        String t = text == null ? "" : text;
        List<KgEdge> all = kgQueryService.allEdges();
        Set<String> seed = new LinkedHashSet<>();
        for (String hint : CROP_HINTS) {
            if (t.contains(hint)) {
                seed.add(hint);
            }
        }
        List<KgEdge> picked;
        if (seed.isEmpty()) {
            picked = all.stream().limit(20).collect(Collectors.toList());
        } else {
            picked = all.stream()
                    .filter(e -> seed.contains(e.getEntity1()) || seed.contains(e.getEntity2())
                            || containsAny(t, e.getEntity1()) || containsAny(t, e.getEntity2()))
                    .limit(40)
                    .collect(Collectors.toList());
        }
        if (picked.isEmpty()) {
            picked = all.stream().limit(12).collect(Collectors.toList());
        }
        return toEchartsGraph(picked, fileName);
    }

    private static boolean containsAny(String text, String entity) {
        return entity != null && !entity.isEmpty() && text.contains(entity);
    }

    private static Map<String, Object> toEchartsGraph(List<KgEdge> edges, String fileName) {
        Map<String, Map<String, Object>> nodeMap = new LinkedHashMap<>();
        List<Map<String, Object>> links = new ArrayList<>();
        Set<String> crops = new HashSet<>(Arrays.asList("水稻", "小麦", "玉米", "大豆", "稻田", "旱地", "谷物", "豆类"));

        for (KgEdge e : edges) {
            addNode(nodeMap, e.getEntity1(), crops);
            addNode(nodeMap, e.getEntity2(), crops);
            Map<String, Object> link = new LinkedHashMap<>();
            link.put("source", e.getEntity1());
            link.put("target", e.getEntity2());
            link.put("name", e.getRelation());
            links.add(link);
        }
        if (fileName != null && !fileName.isEmpty() && !nodeMap.containsKey("上传文件")) {
            Map<String, Object> doc = new LinkedHashMap<>();
            doc.put("id", "doc");
            doc.put("name", "上传:" + fileName);
            doc.put("category", 1);
            doc.put("value", 32);
            nodeMap.put("doc", doc);
        }
        List<Map<String, Object>> nodes = new ArrayList<>(nodeMap.values());
        Map<String, Object> data = new LinkedHashMap<>();
        data.put("nodes", nodes);
        data.put("links", links);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("success", true);
        body.put("data", data);
        return body;
    }

    private static void addNode(Map<String, Map<String, Object>> nodeMap, String name, Set<String> crops) {
        if (name == null || name.isEmpty()) {
            return;
        }
        if (nodeMap.containsKey(name)) {
            return;
        }
        Map<String, Object> n = new LinkedHashMap<>();
        n.put("id", name);
        n.put("name", name);
        int cat = crops.contains(name) ? 0 : 1;
        n.put("category", cat);
        n.put("value", cat == 0 ? 40 : 28);
        nodeMap.put(name, n);
    }
}
