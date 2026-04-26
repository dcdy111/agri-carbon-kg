export function normalizeTier(tier) {
  const value = (tier || 'FREE').toUpperCase()
  if (value === 'ENT') return 'ENTERPRISE'
  return value
}

export function normalizeRole(role) {
  if (role === 0 || role === '0') return 'ADMIN'
  if (role === 1 || role === '1') return 'USER'
  const value = String(role || 'USER').toUpperCase()
  if (value === 'GOV') return 'ADMIN'
  return value === 'ADMIN' ? 'ADMIN' : 'USER'
}

export function mapTierLabel(role) {
  const normalized = normalizeRole(role)
  return normalized === 'ADMIN' ? '管理员' : '普通用户'
}

export function mapTierHint(role) {
  const normalized = normalizeRole(role)
  if (normalized === 'ADMIN') return '当前阶段免费开放全部功能，管理员不限次使用'
  return '当前阶段免费开放全部功能，普通用户不限次使用'
}

export function formatQuotaTokenHint(value) {
  const n = Number(value || 0)
  if (n >= 10000) return `${Math.round(n / 10000)} 万`
  return `${n}`
}

export function buildUserMembershipViewModel(payload = {}, fallbackName = '用户') {
  const quota = payload.quota || {}
  const roleKey = normalizeRole(payload.role)
  const tierKey = normalizeTier(payload.tier)
  return {
    displayName: (payload.realname && payload.realname.trim()) || payload.account || fallbackName,
    roleKey,
    tierKey,
    tierLabel: mapTierLabel(roleKey),
    tierHint: mapTierHint(roleKey),
    quotaLimit: Number(quota.dailyReportLimit) || 0,
    quotaUsed: Number(quota.dailyReportUsed) || 0,
    llmTokensLeft: quota.llmTokensLeft != null ? Number(quota.llmTokensLeft) : null
  }
}
