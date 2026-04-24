package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.BaseResponse;
import com.carbon.v2.api.v1.dto.auth.LoginRequest;
import com.carbon.v2.api.v1.dto.auth.LoginResponseData;
import com.carbon.v2.api.v1.dto.auth.RegisterRequest;
import com.carbon.v2.api.v1.entity.User;
import com.carbon.v2.api.v1.mapper.UserMapper;
import com.carbon.v2.api.v1.util.UserRoleNumbers;
import com.carbon.v2.config.JwtService;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.*;

import javax.validation.Valid;
import java.util.HashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {

    @Autowired
    private UserMapper userMapper;

    @Autowired
    private PasswordEncoder passwordEncoder;

    @Autowired
    private JwtService jwtService;

    /**
     * 登录：
     * - 只校验“凭证是否正确 + 账号是否可用”
     * - JWT 里放最小必要 claims（uid/role/tier），让前端能立刻拿到“用户态 + 权限/会员层级”做 UI 分流
     * - 具体业务授权（接口级别/资源级别）由后续的权限体系再细化
     */
    @PostMapping("/login")
    public BaseResponse<LoginResponseData> login(@Valid @RequestBody LoginRequest request) {
        User user = userMapper.findByAccount(request.getAccount());
        if (user == null) {
            return BaseResponse.error(1002, "invalid credentials");
        }
        if (!"ACTIVE".equalsIgnoreCase(user.getStatus())) {
            return BaseResponse.error(1003, "user disabled");
        }
        if (!passwordEncoder.matches(request.getPassword(), user.getPasswordHash())) {
            return BaseResponse.error(1002, "invalid credentials");
        }

        Map<String, Object> claims = new HashMap<>();
        claims.put("uid", user.getId());
        claims.put("role", user.getRole());
        claims.put("tier", user.getTier());

        String token = jwtService.issueToken(user.getAccount(), claims);

        LoginResponseData data = new LoginResponseData();
        data.setAccessToken(token);
        data.setExpiresIn((int) jwtService.getExpiresSeconds());

        data.setUser(toUserData(user));

        return BaseResponse.ok(data);
    }

    /**
     * 注册：
     * - 账号唯一性：由（应用侧校验 + DB 唯一索引）共同保证
     * - 密码只保存 hash（BCrypt），绝不落明文
     * - 注册成功后直接签发 token，减少“注册 -> 再登录”两跳链路，前端更容易形成 MVP 闭环
     *
     * 说明：当前只要求最小字段（account/password/realname/phone/address），其余扩展字段可在“个人资料”模块完善。
     */
    @PostMapping("/register")
    public BaseResponse<LoginResponseData> register(@Valid @RequestBody RegisterRequest request) {
        // 账号唯一校验
        User exists = userMapper.findByAccount(request.getAccount());
        if (exists != null) {
            return BaseResponse.error(1001, "account already exists");
        }

        User u = new User();
        u.setAccount(request.getAccount());
        u.setPasswordHash(passwordEncoder.encode(request.getPassword()));
        u.setRealname(request.getRealname());
        u.setPhone(request.getPhone());
        u.setAddress(request.getAddress());

        // 默认角色/会员
        u.setRole("USER");
        u.setTier("FREE");
        u.setStatus("ACTIVE");

        userMapper.insert(u);

        // 注册后直接登录（返回 JWT），减少前端链路复杂度
        Map<String, Object> claims = new HashMap<>();
        claims.put("uid", u.getId());
        claims.put("role", u.getRole());
        claims.put("tier", u.getTier());
        String token = jwtService.issueToken(u.getAccount(), claims);

        LoginResponseData data = new LoginResponseData();
        data.setAccessToken(token);
        data.setExpiresIn((int) jwtService.getExpiresSeconds());

        data.setUser(toUserData(u));

        return BaseResponse.ok(data);
    }

    /**
     * 退出登录约定：
     * - JWT 为无状态，服务端默认不保存会话，因此这里返回成功即可
     * - 前端收到成功后应删除本地 token（以及用户态缓存），并跳转到登录页
     * - 后续如需“强制失效 token”，可引入黑名单/版本号机制
     */
    @PostMapping("/logout")
    public BaseResponse<Map<String, Object>> logout() {
        Map<String, Object> data = new HashMap<>();
        data.put("logout", true);
        return BaseResponse.ok(data);
    }

    private static LoginResponseData.UserData toUserData(User user) {
        LoginResponseData.UserData ud = new LoginResponseData.UserData();
        ud.setId(user.getId());
        ud.setAccount(user.getAccount());
        ud.setRealname(user.getRealname());
        ud.setRole(UserRoleNumbers.fromDbRole(user.getRole()));
        ud.setTier(user.getTier());
        return ud;
    }
}

