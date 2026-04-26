package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.OperatorCalcRecord;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface OperatorCalcRecordMapper {

    long countByUserId(@Param("userId") long userId, @Param("operatorName") String operatorName);

    List<OperatorCalcRecord> selectPageByUserId(@Param("userId") long userId,
                                                @Param("operatorName") String operatorName,
                                                @Param("offset") long offset,
                                                @Param("size") int size);

    OperatorCalcRecord findById(@Param("id") long id);

    int insert(OperatorCalcRecord row);

    int updateByIdAndUserId(OperatorCalcRecord row);

    int deleteByIdAndUserId(@Param("id") long id, @Param("userId") long userId);
}
