package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.CatalogueNode;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface CatalogueMapper {

    long count();

    Long selectMaxId();

    List<CatalogueNode> findAll();

    CatalogueNode findById(@Param("id") long id);

    int insert(CatalogueNode row);

    int update(CatalogueNode row);

    int deleteById(@Param("id") long id);
}
