package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.mapper.KgFactMapper;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.constraints.NotBlank;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/v1/admin/kg-facts")
public class AdminKgFactController {

    private final KgFactMapper kgFactMapper;

    public AdminKgFactController(KgFactMapper kgFactMapper) {
        this.kgFactMapper = kgFactMapper;
    }

    @GetMapping("/list")
    public List<Map<String, Object>> list(@RequestParam @NotBlank String domain) {
        return kgFactMapper.listByDomain(domain).stream().map(this::toRow).collect(Collectors.toList());
    }

    @PostMapping
    public Map<String, Object> create(@RequestBody KgFact row) {
        kgFactMapper.insert(row);
        return Map.of("id", row.getId(), "ok", true);
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable long id, @RequestBody KgFact row) {
        row.setId(id);
        kgFactMapper.update(row);
        return Map.of("ok", true);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable long id) {
        kgFactMapper.deleteById(id);
        return Map.of("ok", true);
    }

    private Map<String, Object> toRow(KgFact f) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", f.getId());
        m.put("cname", f.getCname());
        m.put("rship", f.getRship());
        m.put("pname", f.getPname());
        m.put("property", f.getProperty());
        return m;
    }
}
