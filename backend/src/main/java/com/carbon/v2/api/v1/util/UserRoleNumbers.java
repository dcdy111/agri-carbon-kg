package com.carbon.v2.api.v1.util;

import java.util.Locale;

/**
 * 与前端登录页数值角色约定对齐：0=管理员，1=普通用户。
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
            default:
                return 1;
        }
    }
}
