package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.QaPortalService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.Map;

/**
 * 农知问答：模板 {success,data:[{example}]}；提问 {success,answer,relatedEntities}。
 */
@RestController
public class QaPortalController {

    private final QaPortalService qaPortalService;

    public QaPortalController(QaPortalService qaPortalService) {
        this.qaPortalService = qaPortalService;
    }

    @GetMapping({"/api/v1/qa/getQuestionTemplates", "/qa/getQuestionTemplates"})
    public Map<String, Object> templates() {
        return qaPortalService.templates();
    }

    @GetMapping({"/api/v1/qa/ask", "/qa/ask"})
    public Map<String, Object> ask(@RequestParam("question") String question) {
        return qaPortalService.ask(question);
    }
}
