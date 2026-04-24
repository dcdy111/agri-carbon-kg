package com.carbon.v2.api.v1.controller;

import com.carbon.v2.api.v1.dto.admin.AdminUserCreateRequest;
import com.carbon.v2.api.v1.dto.admin.AdminUserUpdateRequest;
import com.carbon.v2.api.v1.dto.admin.AdminUserView;
import com.carbon.v2.api.v1.entity.User;
import com.carbon.v2.api.v1.mapper.UserMapper;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import javax.validation.Valid;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@RestController
@RequestMapping("/api/v1/admin/users")
public class AdminUserController {

    private final UserMapper userMapper;
    private final PasswordEncoder passwordEncoder;

    public AdminUserController(UserMapper userMapper, PasswordEncoder passwordEncoder) {
        this.userMapper = userMapper;
        this.passwordEncoder = passwordEncoder;
    }

    @GetMapping("/list")
    public List<AdminUserView> list() {
        return userMapper.findAll().stream().map(this::toView).collect(Collectors.toList());
    }

    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody AdminUserCreateRequest req) {
        if (userMapper.findByAccount(req.getAccount()) != null) {
            return Map.of("ok", false, "message", "account exists");
        }
        User u = new User();
        u.setAccount(req.getAccount());
        u.setPasswordHash(passwordEncoder.encode(req.getPassword()));
        u.setRealname(req.getRealname());
        u.setAge(req.getAge());
        u.setPhone(req.getPhone());
        u.setAddress(req.getAddress());
        u.setRole(req.getRole() != null ? req.getRole().toUpperCase() : "USER");
        u.setTier("FREE");
        u.setStatus("ACTIVE");
        userMapper.insert(u);
        return Map.of("ok", true, "id", u.getId());
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable long id, @Valid @RequestBody AdminUserUpdateRequest req) {
        User u = userMapper.findById(id);
        if (u == null) {
            return Map.of("ok", false, "message", "not found");
        }
        if (req.getRealname() != null) {
            u.setRealname(req.getRealname());
        }
        if (req.getAge() != null) {
            u.setAge(req.getAge());
        }
        if (req.getPhone() != null) {
            u.setPhone(req.getPhone());
        }
        if (req.getAddress() != null) {
            u.setAddress(req.getAddress());
        }
        if (req.getRole() != null) {
            u.setRole(req.getRole().toUpperCase());
        }
        if (req.getStatus() != null) {
            u.setStatus(req.getStatus().toUpperCase());
        }
        userMapper.updateAdminFields(u);
        return Map.of("ok", true);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable long id) {
        userMapper.deleteById(id);
        return Map.of("ok", true);
    }

    private AdminUserView toView(User u) {
        AdminUserView v = new AdminUserView();
        v.setId(u.getId());
        v.setAccount(u.getAccount());
        v.setRealname(u.getRealname());
        v.setAge(u.getAge());
        v.setPhone(u.getPhone());
        v.setAddress(u.getAddress());
        v.setRole(u.getRole());
        v.setTier(u.getTier());
        v.setStatus(u.getStatus());
        return v;
    }
}
