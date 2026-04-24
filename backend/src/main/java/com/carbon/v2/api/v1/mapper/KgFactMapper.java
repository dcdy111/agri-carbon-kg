package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.KgFact;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface KgFactMapper {

    List<KgFact> searchByKeyword(@Param("domain") String domain, @Param("kw") String keyword);

    List<KgFact> listByDomain(@Param("domain") String domain);

    /** 全量（同步 Neo4j 等） */
    List<KgFact> findAll();

    KgFact findById(@Param("id") long id);

    int insert(KgFact row);

    int update(KgFact row);

    int deleteById(@Param("id") long id);

    long countAll();
}
