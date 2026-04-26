export function getAccessToken() {
  return sessionStorage.getItem('access_token') || ''
}

export function getUserId() {
  return sessionStorage.getItem('user_id') || ''
}

export function hasActiveSession() {
  return Boolean(getAccessToken() && getUserId())
}

export function clearAuthSession() {
  sessionStorage.removeItem('user_id')
  sessionStorage.removeItem('token')
  sessionStorage.removeItem('access_token')
  sessionStorage.removeItem('username')
  sessionStorage.removeItem('user_name')
  sessionStorage.removeItem('user_account')
}

export function authHeaders() {
  const token = getAccessToken()
  return token ? { Authorization: `Bearer ${token}` } : {}
}

export function isAuthError(error) {
  const status = error && error.response && error.response.status
  return status === 401 || status === 403
}
