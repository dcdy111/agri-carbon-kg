package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.portal.CarbonTradeEstimateRequest;
import com.carbon.v2.api.v1.service.CarbonTradePortalService;
import com.carbon.v2.api.v1.service.PortalCarbonKnowledgeService;
import com.carbon.v2.api.v1.service.PortalCatalogueService;
import com.carbon.v2.api.v1.service.PortalVisualService;
import com.carbon.v2.api.v1.service.WelcomeStatsService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/portal")
public class PortalController {

    private final WelcomeStatsService welcomeStatsService;
    private final PortalVisualService portalVisualService;
    private final PortalCatalogueService portalCatalogueService;
    private final PortalCarbonKnowledgeService portalCarbonKnowledgeService;
    private final CarbonTradePortalService carbonTradePortalService;

    public PortalController(WelcomeStatsService welcomeStatsService,
                            PortalVisualService portalVisualService,
                            PortalCatalogueService portalCatalogueService,
                            PortalCarbonKnowledgeService portalCarbonKnowledgeService,
                            CarbonTradePortalService carbonTradePortalService) {
        this.welcomeStatsService = welcomeStatsService;
        this.portalVisualService = portalVisualService;
        this.portalCatalogueService = portalCatalogueService;
        this.portalCarbonKnowledgeService = portalCarbonKnowledgeService;
        this.carbonTradePortalService = carbonTradePortalService;
    }

    @GetMapping("/welcome-stats")
    public Map<String, Object> welcomeStats() {
        return welcomeStatsService.welcomePayload();
    }

    @GetMapping("/carbon-map")
    public Map<String, Object> carbonMap() {
        return portalVisualService.carbonMapPayload();
    }

    @GetMapping("/carbon-sink")
    public Map<String, Object> carbonSink() {
        return portalVisualService.carbonSinkPayload();
    }

    @GetMapping("/catalogue-tree")
    public Map<String, Object> catalogueTree() {
        return Map.of("tree", portalCatalogueService.treeForPortal());
    }

    @GetMapping("/carbon-knowledge")
    public Map<String, Object> carbonKnowledge() {
        return portalCarbonKnowledgeService.fullPayload();
    }

    @PostMapping("/carbon-trade/estimate")
    public Map<String, Object> carbonTradeEstimate(@Valid @RequestBody CarbonTradeEstimateRequest request) {
        return carbonTradePortalService.estimate(
                request.getMeasureType(),
                request.getAreaMu(),
                request.getYears(),
                request.getCarbonPrice()
        );
    }
}
