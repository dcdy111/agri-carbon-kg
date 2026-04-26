/** 普通登录态接口统一携带 JWT（与登录页写入的 access_token 一致） */
export function authHeaders() {
  const token = sessionStorage.getItem('access_token');
  return token ? { Authorization: 'Bearer ' + token } : {};
}
