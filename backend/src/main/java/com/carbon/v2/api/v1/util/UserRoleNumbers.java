package com.carbon.v2.api.v1.util;

import java.util.Locale;

/**
 * 与前端登录页 {@code Number(role)} 及管理员分流 {@code 0 || 2 -> 管理端} 对齐的数值角色。
 */
public final class UserRoleNumbers {

    private UserRoleNumbers() {
    }

    public static int fromDbRole(String role) {
        if (role == null) {
            return 1;
        }
        switch (role.toUpperCase(Locale.ROOT)) {
            case "ADMIN":
                return 0;
            case "GOV":
                return 2;
            default:
                return 1;
        }
    }
}
