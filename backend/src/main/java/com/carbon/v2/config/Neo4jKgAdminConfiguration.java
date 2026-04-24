package com.carbon.v2.config;

import com.carbon.v2.api.v1.service.KgGraphNeo4jSyncService;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * Neo4j 未启用时没有 {@link KgGraphNeo4jSyncService}，整段配置不加载，避免空指针注册 Controller。
 * （单独 {@code @RestController} 上的 {@code @ConditionalOnBean} 在组件扫描阶段可能仍会注册 bean，故改为此处 {@code @Bean} 注册。）
 */
@Configuration
@ConditionalOnBean(KgGraphNeo4jSyncService.class)
public class Neo4jKgAdminConfiguration {

    @Bean
    public Neo4jKgSyncEndpoint neo4jKgSyncEndpoint(KgGraphNeo4jSyncService kgGraphNeo4jSyncService) {
        return new Neo4jKgSyncEndpoint(kgGraphNeo4jSyncService);
    }

    @RestController
    @RequestMapping("/api/v1/admin/kg-neo4j")
    public static class Neo4jKgSyncEndpoint {

        private final KgGraphNeo4jSyncService kgGraphNeo4jSyncService;

        public Neo4jKgSyncEndpoint(KgGraphNeo4jSyncService kgGraphNeo4jSyncService) {
            this.kgGraphNeo4jSyncService = kgGraphNeo4jSyncService;
        }

        @PostMapping("/sync")
        public Map<String, Object> sync() {
            return kgGraphNeo4jSyncService.syncFull();
        }
    }
}
