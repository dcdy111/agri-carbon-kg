package com.carbon.v2.bootstrap;

import com.carbon.v2.api.v1.entity.CarbonKnowledgeNode;
import com.carbon.v2.api.v1.entity.CatalogueNode;
import com.carbon.v2.api.v1.mapper.CarbonKnowledgeMapper;
import com.carbon.v2.api.v1.mapper.CatalogueMapper;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.boot.ApplicationArguments;
import org.springframework.boot.ApplicationRunner;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.core.io.Resource;
import org.springframework.core.io.support.PathMatchingResourcePatternResolver;
import org.springframework.stereotype.Component;

import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * 首次启动时从 classpath 导入农业目录与碳效知识树（与前端原静态数据一致）。
 */
@Component
@Order(Ordered.LOWEST_PRECEDENCE)
public class PortalSeedRunner implements ApplicationRunner {

    private static final Map<Long, String> CATALOGUE_ROOT_URL = new HashMap<>();

    static {
        CATALOGUE_ROOT_URL.put(1L, "/crops/food");
        CATALOGUE_ROOT_URL.put(2L, "/crops/economic");
        CATALOGUE_ROOT_URL.put(3L, "/crops/vegetable");
        CATALOGUE_ROOT_URL.put(4L, "/crops/fruit");
    }

    private final CatalogueMapper catalogueMapper;
    private final CarbonKnowledgeMapper carbonKnowledgeMapper;
    private final ObjectMapper objectMapper;

    public PortalSeedRunner(CatalogueMapper catalogueMapper,
                            CarbonKnowledgeMapper carbonKnowledgeMapper,
                            ObjectMapper objectMapper) {
        this.catalogueMapper = catalogueMapper;
        this.carbonKnowledgeMapper = carbonKnowledgeMapper;
        this.objectMapper = objectMapper;
    }

    @Override
    public void run(ApplicationArguments args) throws Exception {
        if (catalogueMapper.count() == 0) {
            Resource res = new PathMatchingResourcePatternResolver()
                    .getResource("classpath:portal/catalogue-tree.json");
            try (InputStream in = res.getInputStream()) {
                JsonNode roots = objectMapper.readTree(in);
                int[] order = {0};
                for (JsonNode cat : roots) {
                    seedCatalogueBranch(cat, 0, order);
                }
            }
        }
        if (carbonKnowledgeMapper.count() == 0) {
            Resource res = new PathMatchingResourcePatternResolver()
                    .getResource("classpath:portal/carbon-knowledge-tree.json");
            try (InputStream in = res.getInputStream()) {
                JsonNode roots = objectMapper.readTree(in);
                int[] order = {0};
                for (JsonNode cat : roots) {
                    seedKnowledgeBranch(cat, 0, order);
                }
            }
        }
    }

    private void seedCatalogueBranch(JsonNode node, long pid, int[] orderCounter) {
        long id = node.get("id").asLong();
        String title = node.get("title").asText();
        String url = null;
        if (node.hasNonNull("url")) {
            String u = node.get("url").asText();
            url = u.startsWith("/") ? u : "/crops/" + u;
        } else if (pid == 0) {
            url = CATALOGUE_ROOT_URL.get(id);
        }
        String content = node.has("content") && !node.get("content").isNull()
                ? node.get("content").asText()
                : null;

        CatalogueNode row = new CatalogueNode();
        row.setId(id);
        row.setPid(pid);
        row.setTitle(title);
        row.setUrl(url);
        row.setContentHtml(content);
        row.setSortOrder(orderCounter[0]++);
        catalogueMapper.insert(row);

        if (node.has("children") && node.get("children").isArray()) {
            int[] childOrder = {0};
            for (JsonNode ch : node.get("children")) {
                seedCatalogueBranch(ch, id, childOrder);
            }
        }
    }

    private void seedKnowledgeBranch(JsonNode node, long parentId, int[] orderCounter) {
        long id = node.get("id").asLong();
        String title = node.get("title").asText();
        String content = node.has("content") && !node.get("content").isNull()
                ? node.get("content").asText()
                : null;

        CarbonKnowledgeNode row = new CarbonKnowledgeNode();
        row.setId(id);
        row.setParentId(parentId);
        row.setTitle(title);
        row.setContentHtml(content);
        row.setSimpleExplain(null);
        row.setStoryJson(null);
        row.setSortOrder(orderCounter[0]++);
        carbonKnowledgeMapper.insert(row);

        if (node.has("children") && node.get("children").isArray()) {
            int[] childOrder = {0};
            for (JsonNode ch : node.get("children")) {
                seedKnowledgeBranch(ch, id, childOrder);
            }
        }
    }
}
