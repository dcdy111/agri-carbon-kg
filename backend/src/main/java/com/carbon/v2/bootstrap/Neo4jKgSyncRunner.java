package com.carbon.v2.bootstrap;

import com.carbon.v2.api.v1.service.KgGraphNeo4jSyncService;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.core.annotation.Order;
import org.springframework.stereotype.Component;

/**
 * Neo4j 启用时，启动后全量同步 MySQL 图谱数据；失败不阻止应用启动（读图将回退 MySQL）。
 */
@Component
@Order(2000)
@ConditionalOnBean(KgGraphNeo4jSyncService.class)
public class Neo4jKgSyncRunner implements ApplicationRunner {

    private static final Logger log = LoggerFactory.getLogger(Neo4jKgSyncRunner.class);

    private final KgGraphNeo4jSyncService kgGraphNeo4jSyncService;

    public Neo4jKgSyncRunner(KgGraphNeo4jSyncService kgGraphNeo4jSyncService) {
        this.kgGraphNeo4jSyncService = kgGraphNeo4jSyncService;
    }

    @Override
    public void run(ApplicationArguments args) {
        try {
            kgGraphNeo4jSyncService.syncFull();
        } catch (Exception e) {
            log.warn("Neo4j 启动全量同步失败，知识图谱接口将使用 MySQL: {}", e.getMessage());
        }
    }
}
