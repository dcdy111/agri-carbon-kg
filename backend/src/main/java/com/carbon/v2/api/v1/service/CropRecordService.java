package com.carbon.v2.api.v1.service;

import com.carbon.v2.api.v1.entity.CropRecord;
import com.carbon.v2.api.v1.mapper.CropRecordMapper;
import org.springframework.stereotype.Service;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@Service
public class CropRecordService {

    private final CropRecordMapper cropRecordMapper;

    public CropRecordService(CropRecordMapper cropRecordMapper) {
        this.cropRecordMapper = cropRecordMapper;
    }

    public Map<String, Object> page(long offset, int size) {
        if (size <= 0) {
            size = 6;
        }
        long totalRows = cropRecordMapper.count();
        long totalPages = totalRows == 0 ? 0 : (totalRows + size - 1) / size;
        List<CropRecord> records = cropRecordMapper.selectPage(offset, size);
        Map<String, Object> body = new LinkedHashMap<>();
        body.put("records", records);
        body.put("total", totalPages);
        return body;
    }

    public CropRecord findById(long id) {
        return cropRecordMapper.findById(id);
    }

    /**
     * 新增：与测算页「农作物碳汇计算」提交体一致，可为仅含
     * cropName、month、emissionIntensity、absorptionIntensity、carbonSink（其余列 NULL）。
     */
    public Map<String, Object> save(CropRecord row) {
        normalize(row);
        Map<String, Object> err = validateForWrite(row);
        if (err != null) {
            return err;
        }
        cropRecordMapper.insert(row);
        Map<String, Object> ok = new LinkedHashMap<>();
        ok.put("ok", true);
        ok.put("cropId", row.getCropId());
        return ok;
    }

    /**
     * 更新：与测算页「更新碳汇数据」PUT 体一致（含 cropId 及全部可编辑字段）。
     */
    public Map<String, Object> update(long cropId, CropRecord row) {
        if (cropRecordMapper.findById(cropId) == null) {
            return fail("记录不存在");
        }
        row.setCropId(cropId);
        normalize(row);
        Map<String, Object> err = validateForWrite(row);
        if (err != null) {
            return err;
        }
        cropRecordMapper.update(row);
        Map<String, Object> ok = new LinkedHashMap<>();
        ok.put("ok", true);
        ok.put("cropId", cropId);
        return ok;
    }

    public void delete(long cropId) {
        cropRecordMapper.deleteById(cropId);
    }

    public List<CropRecord> likeByCropName(String cropName) {
        return cropRecordMapper.findLikeCropName(cropName);
    }

    private static void normalize(CropRecord row) {
        if (row.getCropName() != null) {
            row.setCropName(row.getCropName().trim());
        }
        if (row.getMonth() != null) {
            row.setMonth(row.getMonth().trim());
        }
    }

    /**
     * @return 错误 Map（ok=false），或 null 表示通过
     */
    private static Map<String, Object> validateForWrite(CropRecord row) {
        if (row.getCropName() == null || row.getCropName().isEmpty()) {
            return fail("农作物名称不能为空");
        }
        if (!finite(row.getEmissionIntensity()) || !finite(row.getAbsorptionIntensity()) || !finite(row.getCarbonSink())) {
            return fail("碳排放强度、碳吸收强度、净碳汇强度须为有效数字，请检查输入（经济系数不能为 0、产量等须为数字）");
        }
        return null;
    }

    private static boolean finite(Double d) {
        return d != null && Double.isFinite(d);
    }

    private static Map<String, Object> fail(String message) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("ok", false);
        m.put("message", message);
        return m;
    }
}
