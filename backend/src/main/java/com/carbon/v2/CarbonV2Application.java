package com.carbon.v2;

import com.carbon.v2.config.Neo4jKgAdminConfiguration;
import org.mybatis.spring.annotation.MapperScan;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.context.annotation.ComponentScan;
import org.springframework.context.annotation.FilterType;

@SpringBootApplication
@ComponentScan(
        basePackages = "com.carbon.v2",
        excludeFilters = @ComponentScan.Filter(
                type = FilterType.ASSIGNABLE_TYPE,
                classes = Neo4jKgAdminConfiguration.Neo4jKgSyncEndpoint.class
        )
)
@MapperScan("com.carbon.v2.api.v1.mapper")
public class CarbonV2Application {
    public static void main(String[] args) {
        SpringApplication.run(CarbonV2Application.class, args);
    }
}

