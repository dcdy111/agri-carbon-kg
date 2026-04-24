package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.CropRecord;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface CropRecordMapper {

    long count();

    List<CropRecord> selectPage(@Param("offset") long offset, @Param("size") int size);

    CropRecord findById(@Param("cropId") long cropId);

    int insert(CropRecord row);

    int update(CropRecord row);

    int deleteById(@Param("cropId") long cropId);

    List<CropRecord> findLikeCropName(@Param("cropName") String cropName);
}
