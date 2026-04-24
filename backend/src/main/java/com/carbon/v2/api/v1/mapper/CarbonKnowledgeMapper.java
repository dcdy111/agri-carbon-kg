package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.CarbonKnowledgeNode;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface CarbonKnowledgeMapper {

    long count();

    List<CarbonKnowledgeNode> findAll();

    int insert(CarbonKnowledgeNode row);

    int deleteById(@Param("id") long id);
}
