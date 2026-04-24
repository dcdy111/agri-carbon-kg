package com.carbon.v2.config;

import org.neo4j.driver.AuthTokens;
import org.neo4j.driver.Driver;
import org.neo4j.driver.GraphDatabase;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

@Configuration
@EnableConfigurationProperties(Neo4jProperties.class)
public class Neo4jConfig {

    @Bean(destroyMethod = "close")
    @ConditionalOnProperty(name = "app.neo4j.enabled", havingValue = "true")
    public Driver neo4jDriver(Neo4jProperties props) {
        return GraphDatabase.driver(props.getUri(),
                AuthTokens.basic(props.getUsername(), props.getPassword()));
    }
}
