package com.carbon.v2.api.v1.mapper;

import com.carbon.v2.api.v1.entity.User;
import org.apache.ibatis.annotations.Mapper;
import org.apache.ibatis.annotations.Param;

import java.util.List;

@Mapper
public interface UserMapper {
    User findByAccount(@Param("account") String account);
    User findById(@Param("id") Long id);
    int insert(User user);
    int update(User user);

    List<User> findAll();

    int deleteById(@Param("id") long id);

    int updateAdminFields(User user);
}

