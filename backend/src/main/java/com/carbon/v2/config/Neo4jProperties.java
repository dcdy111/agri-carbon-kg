package com.carbon.v2.config;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Neo4j 连接；启用见 {@code app.neo4j.enabled}。
 */
@ConfigurationProperties(prefix = "app.neo4j")
public class Neo4jProperties {

    private boolean enabled;
    private String uri = "bolt://localhost:7687";
    private String username = "neo4j";
    private String password = "password";
    private String database = "neo4j";

    public boolean isEnabled() {
        return enabled;
    }

    public void setEnabled(boolean enabled) {
        this.enabled = enabled;
    }

    public String getUri() {
        return uri;
    }

    public void setUri(String uri) {
        this.uri = uri;
    }

    public String getUsername() {
        return username;
    }

    public void setUsername(String username) {
        this.username = username;
    }

    public String getPassword() {
        return password;
    }

    public void setPassword(String password) {
        this.password = password;
    }

    public String getDatabase() {
        return database;
    }

    public void setDatabase(String database) {
        this.database = database;
    }
}
