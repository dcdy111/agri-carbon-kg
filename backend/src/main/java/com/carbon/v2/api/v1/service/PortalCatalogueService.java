package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.CatalogueNode;
import com.carbon.v2.api.v1.mapper.CatalogueMapper;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
public class PortalCatalogueService {

    private final CatalogueMapper catalogueMapper;

    public PortalCatalogueService(CatalogueMapper catalogueMapper) {
        this.catalogueMapper = catalogueMapper;
    }

    /**
     * 与前端 xtree 一致：分类含 children，叶子含 content。
     */
    public List<Map<String, Object>> treeForPortal() {
        List<CatalogueNode> all = catalogueMapper.findAll();
        Map<Long, List<CatalogueNode>> byPid = all.stream().collect(Collectors.groupingBy(CatalogueNode::getPid));
        List<CatalogueNode> roots = byPid.getOrDefault(0L, List.of()).stream()
                .sorted(Comparator.comparing(CatalogueNode::getSortOrder).thenComparing(CatalogueNode::getId))
                .collect(Collectors.toList());
        List<Map<String, Object>> out = new ArrayList<>();
        for (CatalogueNode r : roots) {
            out.add(toBranch(r, byPid));
        }
        return out;
    }

    private Map<String, Object> toBranch(CatalogueNode node, Map<Long, List<CatalogueNode>> byPid) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", node.getId());
        m.put("title", node.getTitle());
        if (node.getUrl() != null) {
            m.put("url", node.getUrl());
        }
        List<CatalogueNode> children = byPid.getOrDefault(node.getId(), List.of()).stream()
                .sorted(Comparator.comparing(CatalogueNode::getSortOrder).thenComparing(CatalogueNode::getId))
                .collect(Collectors.toList());
        if (!children.isEmpty()) {
            List<Map<String, Object>> chMaps = new ArrayList<>();
            for (CatalogueNode c : children) {
                chMaps.add(toLeafOrBranch(c, byPid));
            }
            m.put("children", chMaps);
        } else if (node.getContentHtml() != null) {
            m.put("content", node.getContentHtml());
        }
        return m;
    }

    private Map<String, Object> toLeafOrBranch(CatalogueNode node, Map<Long, List<CatalogueNode>> byPid) {
        List<CatalogueNode> children = byPid.getOrDefault(node.getId(), List.of());
        if (!children.isEmpty()) {
            return toBranch(node, byPid);
        }
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", node.getId());
        m.put("title", node.getTitle());
        if (node.getUrl() != null) {
            m.put("url", node.getUrl());
        }
        m.put("content", node.getContentHtml() != null ? node.getContentHtml() : "");
        return m;
    }
}
