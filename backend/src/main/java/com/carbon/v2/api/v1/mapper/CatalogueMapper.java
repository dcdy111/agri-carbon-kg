package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.CatalogueNode;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface CatalogueMapper {

    long count();

    List<CatalogueNode> findAll();

    int insert(CatalogueNode row);
}
