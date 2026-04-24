package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.BaseResponse;
import com.carbon.v2.api.v1.mapper.UserMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/users")
public class PublicUserController {

    @Autowired
    private UserMapper userMapper;

    /**
     * 注册页配套接口：检查账号是否可用。
     *
     * 约定：
     * - 只返回 available，不暴露“该账号对应的用户信息”，避免信息枚举风险进一步扩大
     * - 仍建议配合前端做请求节流/防刷；服务端后续可加限流与审计
     */
    @GetMapping("/check")
    public BaseResponse<Map<String, Object>> check(@RequestParam("account") String account) {
        boolean available = userMapper.findByAccount(account) == null;
        Map<String, Object> data = new HashMap<>();
        data.put("account", account);
        data.put("available", available);
        return BaseResponse.ok(data);
    }
}

