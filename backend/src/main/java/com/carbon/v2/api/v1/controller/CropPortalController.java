package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.entity.CropRecord;
import com.carbon.v2.api.v1.service.CropRecordService;
import org.springframework.http.MediaType;
import org.springframework.web.bind.annotation.*;

import java.util.List;
import java.util.Map;

/**
 * 农田碳计算记录。路径同时支持 /api/v1/crop 与 /crop，与前端 axios 一致。
 */
@RestController
public class CropPortalController {

    private final CropRecordService cropRecordService;

    public CropPortalController(CropRecordService cropRecordService) {
        this.cropRecordService = cropRecordService;
    }

    @GetMapping({"/api/v1/crop/pages", "/crop/pages"})
    public Map<String, Object> pages(@RequestParam("num") long offset,
                                     @RequestParam("size") int size) {
        return cropRecordService.page(offset, size);
    }

    @GetMapping({"/api/v1/crop/selectId", "/crop/selectId"})
    public CropRecord selectId(@RequestParam("id") long id) {
        return cropRecordService.findById(id);
    }

    @PostMapping(value = {"/api/v1/crop/save", "/crop/save"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> save(@RequestBody CropRecord row) {
        return cropRecordService.save(row);
    }

    @PutMapping(value = {"/api/v1/crop/{cropId}", "/crop/{cropId}"}, consumes = MediaType.APPLICATION_JSON_VALUE)
    public Map<String, Object> update(@PathVariable long cropId, @RequestBody CropRecord row) {
        return cropRecordService.update(cropId, row);
    }

    @DeleteMapping({"/api/v1/crop/{cropId}", "/crop/{cropId}"})
    public String delete(@PathVariable long cropId) {
        cropRecordService.delete(cropId);
        return "删除成功";
    }

    @GetMapping({"/api/v1/crop/like", "/crop/like"})
    public List<CropRecord> like(@RequestParam("cropName") String cropName) {
        return cropRecordService.likeByCropName(cropName);
    }
}
