package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.entity.KgFact;
import com.carbon.v2.api.v1.service.KgQueryService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

/**
 * 图谱关键字查询：返回数组（非 BaseResponse），字段 cname/rship/pname/property。
 */
@RestController
public class KgFactPortalController {

    private final KgQueryService kgQueryService;

    public KgFactPortalController(KgQueryService kgQueryService) {
        this.kgQueryService = kgQueryService;
    }

    @GetMapping({"/api/v1/crops/listByKeyWord", "/crops/listByKeyWord"})
    public List<KgFact> crops(@RequestParam("keyword") String keyword) {
        return kgQueryService.searchFacts("crops", keyword);
    }

    @GetMapping({"/api/v1/carbon/listByKeyWord", "/carbon/listByKeyWord"})
    public List<KgFact> carbon(@RequestParam("keyword") String keyword) {
        return kgQueryService.searchFacts("carbon", keyword);
    }

    @GetMapping({"/api/v1/knowledge/listByKeyWord", "/knowledge/listByKeyWord"})
    public List<KgFact> knowledge(@RequestParam("keyword") String keyword) {
        return kgQueryService.searchFacts("knowledge", keyword);
    }
}
