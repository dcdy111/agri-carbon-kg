package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.KgEdge;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface KgEdgeMapper {

    List<KgEdge> findAll();

    List<KgEdge> searchByEntity(@Param("entity") String entity);

    List<KgEdge> searchByTriple(@Param("e1") String e1, @Param("rel") String rel, @Param("e2") String e2);

    List<String> listEntityNames();

    List<String> listRelationNames();
}
