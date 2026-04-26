package com.carbon.v2.api.v1.mapper;

import org.apache.ibatis.annotations.Param;

public interface PortalVisualPayloadMapper {

    String selectPayloadJson(@Param("payloadKey") String payloadKey);

    int insertPayload(@Param("payloadKey") String payloadKey, @Param("payloadJson") String payloadJson);

    int updatePayload(@Param("payloadKey") String payloadKey, @Param("payloadJson") String payloadJson);
}
