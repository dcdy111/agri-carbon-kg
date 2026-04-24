package com.carbon.v2.api.v1.mapper;

import org.apache.ibatis.annotations.Mapper;

import java.util.List;

@Mapper
public interface QaTemplateMapper {

    List<String> listExamples();
}
