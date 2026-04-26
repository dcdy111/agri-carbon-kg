package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.service.OperatorCalcRecordService;
import org.springframework.http.MediaType;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/operator-records")
public class OperatorCalcRecordController {

    private final OperatorCalcRecordService operatorCalcRecordService;

    public OperatorCalcRecordController(OperatorCalcRecordService operatorCalcRecordService) {
        this.operatorCalcRecordService = operatorCalcRecordService;
    }

    @GetMapping
    public Map<String, Object> page(Authentication authentication,
                                    @RequestParam(value = "operatorName", required = false) String operatorName,
                                    @RequestParam(value = "page", defaultValue = "1") long page,
                                    @RequestParam(value = "size", defaultValue = "10") int size) {
        return operatorCalcRecordService.page(authentication, operatorName, page, size);
    }

    @PostMapping(consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> save(Authentication authentication, @RequestBody Map<String, Object> body) {
        return operatorCalcRecordService.save(authentication, body);
    }

    @PutMapping(value = "/{id}", consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> update(Authentication authentication,
                                      @PathVariable("id") long id,
                                      @RequestBody Map<String, Object> body) {
        return operatorCalcRecordService.update(authentication, id, body);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(Authentication authentication, @PathVariable("id") long id) {
        return operatorCalcRecordService.delete(authentication, id);
    }
}
