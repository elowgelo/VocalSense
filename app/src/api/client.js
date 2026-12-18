const API_BASE = '/api';

const TOKEN_KEY = 'vs_token';
const REFRESH_TOKEN_KEY = 'vs_refresh_token';
const USER_KEY = 'vs_user';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function getAuthenticatedAudioUrl(url) {
  if (!url) return '';
  if (url.startsWith('blob:') || url.startsWith('data:')) return url;
  const token = getToken();
  if (!token || !url.includes('/voice/audio/')) return url;
  const sep = url.includes('?') ? '&' : '?';
  return `${url}${sep}token=${encodeURIComponent(token)}`;
}

export function setToken(token) {
  if (token) localStorage.setItem(TOKEN_KEY, token);
  else localStorage.removeItem(TOKEN_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY);
}

export function setRefreshToken(token) {
  if (token) localStorage.setItem(REFRESH_TOKEN_KEY, token);
  else localStorage.removeItem(REFRESH_TOKEN_KEY);
}

export function getStoredUser() {
  try {
    return JSON.parse(localStorage.getItem(USER_KEY) || 'null');
  } catch {
    return null;
  }
}

export function setStoredUser(user) {
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user));
  else localStorage.removeItem(USER_KEY);
  if (typeof window !== 'undefined') window.dispatchEvent(new Event('auth-change'));
}

export function isAdminUser(u = getStoredUser()) {
  if (!u) return false;
  const r = String(u.role || '').toUpperCase();
  return r === 'SUPERADMIN' || r === 'ADMIN' || u.is_admin === true;
}

export function setAuthData(token, user) {
  setToken(token);
  setStoredUser(user);
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(REFRESH_TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
  if (typeof window !== 'undefined') window.dispatchEvent(new Event('auth-change'));
}

async function request(path, { method = 'GET', body, auth = true, isFormData = false } = {}) {
  const headers = {};
  if (!isFormData) {
    headers['Content-Type'] = 'application/json';
  }

  const token = getToken();
  if (auth && token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  let requestBody = body;
  if (!isFormData && body !== undefined) {
    requestBody = JSON.stringify(body);
  }

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: requestBody,
    });
  } catch (netErr) {
    throw new Error('Gagal terhubung ke server backend VocalSense. Pastikan layanan aktif.');
  }

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const data = await res.json();
      if (typeof data.detail === 'string') {
        detail = data.detail;
      } else if (Array.isArray(data.detail)) {
        detail = data.detail.map(d => d.msg || (d.loc ? `${d.loc.slice(-1)[0]}: ${d.msg}` : JSON.stringify(d))).join('; ');
      } else if (data.detail && typeof data.detail === 'object') {
        detail = JSON.stringify(data.detail);
      } else if (data.message && typeof data.message === 'string') {
        detail = data.message;
      } else {
        detail = JSON.stringify(data);
      }
    } catch {}

    // Handle 401 Unauthorized globally
    if (res.status === 401 && auth) {
      clearAuth();
    }

    const err = new Error(detail);
    err.status = res.status;
    throw err;
  }

  if (res.status === 204) return null;
  const contentType = res.headers.get('content-type') || '';
  if (contentType.includes('application/json')) {
    return res.json();
  }
  return res.text();
}

export const api = {
  // --- Auth ---
  register(name, email, password, tier = 'free') {
    return request('/auth/register', { method: 'POST', body: { name, email, password, tier }, auth: false });
  },
  async login(email, password, totp_code = undefined) {
    const body = totp_code ? { email, password, totp_code } : { email, password };
    const data = await request('/auth/login', { method: 'POST', body, auth: false });
    if (data.access_token) setToken(data.access_token);
    if (data.refresh_token) setRefreshToken(data.refresh_token);
    if (data.user) setStoredUser(data.user);
    return data;
  },
  async refreshToken() {
    const rf = getRefreshToken();
    if (!rf) throw new Error('Tidak ada refresh token.');
    const data = await request('/auth/refresh', { method: 'POST', body: { refresh_token: rf }, auth: false });
    if (data.access_token) setToken(data.access_token);
    if (data.refresh_token) setRefreshToken(data.refresh_token);
    if (data.user) setStoredUser(data.user);
    return data;
  },
  async logout() {
    try {
      const rf = getRefreshToken();
      await request('/auth/logout', { method: 'POST', body: { refresh_token: rf } });
    } catch {}
    clearAuth();
  },
  async googleLogin(token, email, name) {
    const data = await request('/auth/google', { method: 'POST', body: { token, email, name }, auth: false });
    if (data.access_token) setToken(data.access_token);
    if (data.refresh_token) setRefreshToken(data.refresh_token);
    if (data.user) setStoredUser(data.user);
    return data;
  },
  forgotPassword(email) {
    return request('/auth/forgot-password', { method: 'POST', body: { email }, auth: false });
  },
  resetPassword(token, new_password) {
    return request('/auth/reset-password', { method: 'POST', body: { token, new_password }, auth: false });
  },
  async getMe() {
    const res = await request('/auth/me');
    const u = res?.user || res;
    if (u?.id) {
      const stored = getStoredUser() || {};
      setStoredUser({ ...stored, ...u });
    }
    return res;
  },
  getCurrentUser() {
    return this.getMe();
  },

  // --- Profile & Studio Settings ---
  async getProfile() {
    const res = await request('/user/profile');
    if (res?.user) {
      const stored = getStoredUser() || {};
      const avatar = res.user.avatar_url ?? res.profile?.avatar_url ?? stored.avatar_url;
      setStoredUser({ ...stored, ...res.user, avatar_url: avatar });
    }
    return res;
  },
  getPublicProfile(identifier) {
    return request(`/user/public/${encodeURIComponent(identifier)}`, { auth: !!getToken() });
  },
  async updateProfile(payload) {
    const res = await request('/user/profile', {
      method: 'PUT',
      body: payload,
    });
    if (res && res.user) {
      const stored = getStoredUser() || {};
      const avatar = res.user.avatar_url ?? res.profile?.avatar_url ?? stored.avatar_url;
      setStoredUser({ ...stored, ...res.user, avatar_url: avatar });
    }
    return res;
  },
  async uploadAvatar(file) {
    const fd = new FormData();
    fd.append('file', file);
    const res = await request('/user/avatar', { method: 'POST', body: fd, isFormData: true });
    if (res?.avatar_url !== undefined) {
      const stored = getStoredUser() || {};
      setStoredUser({ ...stored, avatar_url: res.avatar_url });
    }
    return res;
  },
  async deleteAvatar() {
    const res = await request('/user/avatar', { method: 'DELETE' });
    const stored = getStoredUser() || {};
    setStoredUser({ ...stored, avatar_url: null });
    return res;
  },
  changePassword(current_password, new_password) {
    return request('/user/change-password', {
      method: 'POST',
      body: { current_password, new_password },
    });
  },
  setup2FA() {
    return request('/user/2fa/setup', { method: 'POST' });
  },
  verify2FA(code) {
    return request('/user/2fa/verify', { method: 'POST', body: { code } });
  },
  disable2FA(code) {
    return request('/user/2fa/disable', { method: 'POST', body: { code } });
  },
  getBackupCodes(regenerate = false) {
    return request(regenerate ? '/user/2fa/backup-codes/regenerate' : '/user/2fa/backup-codes', {
      method: regenerate ? 'POST' : 'GET',
    });
  },
  revokeOtherSessions() {
    return request('/auth/revoke-other-sessions', {
      method: 'POST',
      body: { refresh_token: getRefreshToken() || '' },
    });
  },

  // --- Vocal Tools ---
  tunerCalibrate(payload = { noise_floor_db: -50.0, sensitivity: 1.0 }) {
    return request('/audio/tuner-calibrate', { method: 'POST', body: payload, auth: false });
  },
  vocalRangeTest(payload) {
    return request('/vocal-range/test', { method: 'POST', body: payload });
  },
  analyzeSinging(formData) {
    return request('/voice/analyze-singing', { method: 'POST', body: formData, isFormData: true });
  },

  // --- Reports & Studio ---
  createReport(payload) {
    return request('/reports', { method: 'POST', body: payload });
  },
  getReports() {
    return request('/reports');
  },
  getReportsHistory() {
    return request('/reports/history');
  },
  getReport(id) {
    return request(`/reports/${id}`);
  },
  deleteReport(id) {
    return request(`/reports/${id}`, { method: 'DELETE' });
  },
  deleteReports() {
    return request('/reports', { method: 'DELETE' });
  },
  deleteReportsHistory() {
    return request('/reports/history', { method: 'DELETE' });
  },
  compareReports(session_id_a, session_id_b) {
    return request('/reports/compare', { method: 'POST', body: { session_id_a, session_id_b } });
  },
  async downloadReportMidi(reportId) {
    const token = getToken();
    const res = await fetch(`${API_BASE}/reports/${encodeURIComponent(reportId)}/midi`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      let detail = 'Gagal mengunduh berkas MIDI.';
      try {
        const data = await res.json();
        if (data?.detail) detail = data.detail;
      } catch {}
      const err = new Error(detail);
      err.status = res.status;
      throw err;
    }
    return res.blob();
  },

  // --- Analytics & Coach ---
  getVocalProgress() {
    return request('/analytics/vocal-progress');
  },
  getStreak() {
    return request('/analytics/streak');
  },
  claimDailyStreakReward() {
    return request('/analytics/streak/claim', { method: 'POST' });
  },
  getAiCoachStatus() {
    return request('/ai-coach/status');
  },
  generateCurriculum(target_weakness = 'Presisi Akurasi Pitch', duration_days = null) {
    return request('/ai-coach/generate-curriculum', {
      method: 'POST',
      body: { target_weakness, duration_days },
    });
  },
  chatWithMaestro(message) {
    return request('/ai-coach/chat', {
      method: 'POST',
      body: { message },
    });
  },
  getCoachChatHistory() {
    return request('/ai-coach/chat/history');
  },
  resetCoachChatHistory() {
    return request('/ai-coach/chat/history', {
      method: 'DELETE',
    });
  },
  getActiveCurriculumPlan() {
    return request('/ai-coach/active-plan');
  },
  resetCurriculumPlan() {
    return request('/ai-coach/active-plan', {
      method: 'DELETE',
    });
  },
  completeCurriculumDay(day, planId = null) {
    return request('/ai-coach/complete-day', {
      method: 'POST',
      body: { day, plan_id: planId },
    });
  },
  evaluateDrill(drill_type, target_notes, sung_notes) {
    return request('/ai-coach/drills/evaluate', {
      method: 'POST',
      body: { drill_type, target_notes, sung_notes },
    });
  },
  getDrillsCatalog() {
    return request('/drills/catalog');
  },

  // --- Subscriptions & Billing ---
  getSubscriptionPlans() {
    return request('/subscriptions/plans', { auth: false });
  },
  validatePromoCode(plan_id, promo_code) {
    return request('/subscriptions/validate-promo', {
      method: 'POST',
      body: { plan_id, promo_code },
    });
  },
  checkoutSubscription(payload) {
    const body = typeof payload === 'string' ? { plan_id: payload, payment_method: 'QRIS' } : payload;
    return request('/subscriptions/checkout', { method: 'POST', body });
  },
  getTransactionStatus(order_id) {
    return request(`/subscriptions/transactions/${encodeURIComponent(order_id)}/status`);
  },
  cancelTransaction(order_id) {
    return request(`/subscriptions/transactions/${encodeURIComponent(order_id)}/cancel`, { method: 'POST' });
  },
  getInvoices() {
    return request('/subscriptions/invoices');
  },
  cancelSubscription() {
    return request('/subscriptions/cancel', { method: 'POST' });
  },
  async downloadInvoiceDocument(invoiceId, filenameHint = 'faktur-vocalsense.html') {
    const token = getToken();
    const res = await fetch(`${API_BASE}/subscriptions/invoices/${invoiceId}/document`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Gagal mengunduh faktur.');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filenameHint;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  async downloadInvoicesZip() {
    const token = getToken();
    const res = await fetch(`${API_BASE}/subscriptions/invoices/export-zip`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Gagal mengunduh arsip faktur ZIP.');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'VocalSense_Faktur_Pajak.zip';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  // --- Admin Console Suite (FR-023 & FR-024) ---
  getAdminUsers(params = {}) {
    const clean = {};
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') clean[k] = v;
    });
    const qs = new URLSearchParams(clean).toString();
    return request(`/admin/users${qs ? `?${qs}` : ''}`);
  },
  updateAdminUserTier(userId, tier, reason, duration_mode = '30d') {
    return request(`/admin/users/${userId}/tier`, {
      method: 'PUT',
      body: { tier, duration_mode, reason },
    });
  },
  toggleAdminUserSuspension(userId, is_suspended, reason) {
    return request(`/admin/users/${userId}/suspend`, {
      method: 'PUT',
      body: { is_suspended, reason },
    });
  },
  getAdminAnalytics(range = '30d') {
    return request(`/admin/analytics?range=${encodeURIComponent(range)}`);
  },
  getAdminTelemetry() {
    return request('/admin/telemetry');
  },
  getAdminConfig() {
    return request('/admin/config');
  },
  updateAdminConfig(payload) {
    return request('/admin/config', {
      method: 'PUT',
      body: payload,
    });
  },
  resetAdminConfig(reason = 'Reset parameter sistem ke standar pabrik Konservatori') {
    return request(`/admin/config/reset?reason=${encodeURIComponent(reason)}`, {
      method: 'POST',
    });
  },
  getAdminAuditLogs(limit = 50) {
    return request(`/admin/audit-logs?limit=${limit}`);
  },
  async downloadAdminUsersCsv(params = {}) {
    const clean = {};
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') clean[k] = v;
    });
    const qs = new URLSearchParams(clean).toString();
    const token = getToken();
    const res = await fetch(`${API_BASE}/admin/users/export.csv${qs ? `?${qs}` : ''}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Gagal mengunduh CSV manajemen pengguna.');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'VocalSense_Manajemen_Pengguna.csv';
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  async downloadAdminAnalyticsCsv(range = '30d') {
    const token = getToken();
    const res = await fetch(`${API_BASE}/admin/analytics/export.csv?range=${encodeURIComponent(range)}`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) throw new Error('Gagal mengunduh CSV laporan finansial.');
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `VocalSense_Laporan_Finansial_${range}.csv`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },

  // --- System ---
  health() {
    return request('/health', { auth: false });
  },
};
