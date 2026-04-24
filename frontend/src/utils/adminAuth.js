/** 管理端接口需在 Header 携带 JWT（与登录页写入的 access_token 一致） */
export function adminAuthHeaders() {
  const t = sessionStorage.getItem('access_token');
  return t ? { Authorization: 'Bearer ' + t } : {};
}
