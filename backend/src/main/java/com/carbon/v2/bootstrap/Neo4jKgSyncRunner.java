package com.carbon.v2.bootstrap;

import com.carbon.v2.api.v1.service.KgGraphNeo4jSyncService;
import com.carbon.v2.config.Neo4jProperties;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

/**
 * Neo4j 启用时，启动后全量同步 graph_portal 数据集；资源缺失时回退 MySQL。
 */
@Component
@Order(2000)
public class Neo4jKgSyncRunner implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(Neo4jKgSyncRunner.class);

    private final KgGraphNeo4jSyncService kgGraphNeo4jSyncService;
    private final Neo4jProperties neo4jProperties;

    public Neo4jKgSyncRunner(KgGraphNeo4jSyncService kgGraphNeo4jSyncService,
                             Neo4jProperties neo4jProperties) {
        this.kgGraphNeo4jSyncService = kgGraphNeo4jSyncService;
        this.neo4jProperties = neo4jProperties;
    }

    @Override
    public void run(ApplicationArguments args) {
        if (!neo4jProperties.isEnabled()) {
            log.info("Neo4j 未启用，跳过图谱同步");
            return;
        }
        try {
            kgGraphNeo4jSyncService.syncFull();
        } catch (Exception e) {
            log.warn("Neo4j 启动全量同步失败，知识图谱接口将使用 MySQL: {}", e.getMessage());
        }
    }
}
