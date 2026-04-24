package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.BaseResponse;
import com.carbon.v2.api.v1.dto.user.MeResponseData;
import com.carbon.v2.api.v1.dto.user.UpdateProfileRequest;
import com.carbon.v2.api.v1.entity.User;
import com.carbon.v2.api.v1.mapper.UserMapper;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;
import java.util.Optional;

@RestController
@RequestMapping("/api/v1/users")
public class UserController {

    @Autowired
    private UserMapper userMapper;

    @GetMapping("/me")
    public BaseResponse<MeResponseData> me() {
        // 通过 SecurityContext 中的 subject(account) 找到用户
        String account = Optional.ofNullable(org.springframework.security.core.context.SecurityContextHolder.getContext().getAuthentication())
                .map(a -> (String) a.getPrincipal())
                .orElse(null);
        if (account == null) {
            return BaseResponse.error(1002, "unauthenticated");
        }

        User user = userMapper.findByAccount(account);
        if (user == null) {
            return BaseResponse.error(1002, "unauthenticated");
        }

        MeResponseData data = new MeResponseData();
        data.setId(user.getId());
        data.setAccount(user.getAccount());
        data.setRealname(user.getRealname());
        data.setPhone(user.getPhone());
        data.setAddress(user.getAddress());
        data.setRole(user.getRole());
        data.setTier(user.getTier());
        data.setStatus(user.getStatus());
        MeResponseData.Quota q = new MeResponseData.Quota();
        q.setDailyReportLimit(5);
        q.setDailyReportUsed(0);
        q.setLlmTokensLeft(120000);
        data.setQuota(q);
        return BaseResponse.ok(data);
    }

    @PutMapping("/me")
    public BaseResponse<MeResponseData> updateMe(@Valid @RequestBody UpdateProfileRequest request) {
        String account = Optional.ofNullable(org.springframework.security.core.context.SecurityContextHolder.getContext().getAuthentication())
                .map(a -> (String) a.getPrincipal())
                .orElse(null);
        if (account == null) {
            return BaseResponse.error(1002, "unauthenticated");
        }

        User user = userMapper.findByAccount(account);
        if (user == null) {
            return BaseResponse.error(1002, "unauthenticated");
        }

        user.setRealname(request.getRealname());
        user.setPhone(request.getPhone());
        user.setAddress(request.getAddress());
        userMapper.update(user);

        MeResponseData data = new MeResponseData();
        data.setId(user.getId());
        data.setAccount(user.getAccount());
        data.setRealname(user.getRealname());
        data.setPhone(user.getPhone());
        data.setAddress(user.getAddress());
        data.setRole(user.getRole());
        data.setTier(user.getTier());
        data.setStatus(user.getStatus());
        MeResponseData.Quota q = new MeResponseData.Quota();
        q.setDailyReportLimit(5);
        q.setDailyReportUsed(0);
        q.setLlmTokensLeft(120000);
        data.setQuota(q);
        return BaseResponse.ok(data);
    }
}

