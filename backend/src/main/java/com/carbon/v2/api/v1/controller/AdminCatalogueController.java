package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.admin.CatalogueUpsertRequest;
import com.carbon.v2.api.v1.entity.CatalogueNode;
import com.carbon.v2.api.v1.mapper.CatalogueMapper;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/v1/admin/catalogue")
public class AdminCatalogueController {

    private final CatalogueMapper catalogueMapper;

    public AdminCatalogueController(CatalogueMapper catalogueMapper) {
        this.catalogueMapper = catalogueMapper;
    }

    @GetMapping("/list")
    public List<Map<String, Object>> list() {
        return catalogueMapper.findAll().stream().map(this::toRow).collect(Collectors.toList());
    }

    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody CatalogueUpsertRequest req) {
        long nextId = nextId();
        CatalogueNode row = new CatalogueNode();
        row.setId(nextId);
        row.setPid(req.getPid());
        row.setTitle(req.getTitle());
        row.setUrl(req.getUrl());
        row.setContentHtml(req.getContentHtml());
        row.setSortOrder(req.getSortOrder() != null ? req.getSortOrder() : 0);
        catalogueMapper.insert(row);
        return Map.of("id", nextId, "ok", true);
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable long id, @Valid @RequestBody CatalogueUpsertRequest req) {
        CatalogueNode row = new CatalogueNode();
        row.setId(id);
        row.setPid(req.getPid());
        row.setTitle(req.getTitle());
        row.setUrl(req.getUrl());
        row.setContentHtml(req.getContentHtml());
        row.setSortOrder(req.getSortOrder() != null ? req.getSortOrder() : 0);
        catalogueMapper.update(row);
        return Map.of("ok", true);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable long id) {
        catalogueMapper.deleteById(id);
        return Map.of("ok", true);
    }

    private Map<String, Object> toRow(CatalogueNode n) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", n.getId());
        m.put("title", n.getTitle());
        m.put("url", n.getUrl() != null ? n.getUrl() : "");
        m.put("pid", n.getPid());
        return m;
    }

    private long nextId() {
        Long max = catalogueMapper.selectMaxId();
        return (max == null ? 0L : max) + 1L;
    }
}
