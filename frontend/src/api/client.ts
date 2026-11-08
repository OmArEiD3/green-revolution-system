import axios from 'axios';
import {
  Member, Receipt, Practice, PracticeType, DashboardData,
  StreetData, MemberStatement, CommercialReportResponse, BackupInspectResult,
  DeliveryStop, DeliveryAutoMergeResponse, RouteTemplate
} from '../types';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || '/api',
  headers: {
    'Content-Type': 'application/json',
  },
  withCredentials: true,
});

// --- CSRF handling ---
// When the frontend and backend share the same site, axios can read the
// "csrftoken" cookie directly and echo it back automatically. But when they
// are on different domains (e.g. a Vercel frontend calling a PythonAnywhere
// backend), browsers never expose one site's cookies to another site's
// JavaScript -- so that automatic cookie-reading approach silently does
// nothing there. Instead, we fetch the token from a small JSON endpoint
// (readable cross-origin, since it's a normal response body) and attach it
// to every unsafe request ourselves.
let csrfToken: string | null = null;

async function ensureCsrfToken(): Promise<string | null> {
  if (csrfToken) return csrfToken;
  try {
    const res = await api.get('/auth/csrf/');
    csrfToken = res.data.csrfToken;
  } catch {
    csrfToken = null;
  }
  return csrfToken;
}

const UNSAFE_METHODS = ['post', 'put', 'patch', 'delete'];

api.interceptors.request.use(async (config) => {
  if (config.method && UNSAFE_METHODS.includes(config.method.toLowerCase())) {
    const token = await ensureCsrfToken();
    if (token) {
      config.headers = config.headers || {};
      config.headers['X-CSRFToken'] = token;
    }
  }
  return config;
});

// Fast in-memory cache to make tab-switching and navigation instantaneous
const apiCache = new Map<string, { data: any; expiry: number }>();

export function clearApiCache() {
  apiCache.clear();
}

api.interceptors.response.use(
  (response) => {
    const method = response.config.method?.toLowerCase();
    if (method && ['post', 'put', 'patch', 'delete'].includes(method)) {
      clearApiCache();
    }
    return response;
  },
  (error) => Promise.reject(error)
);

// The CSRF token rotates on login/logout (Django does this deliberately to
// prevent session fixation), so force a refetch right after either happens.
function resetCsrfToken() {
  csrfToken = null;
  clearApiCache();
}

// The backend paginates list endpoints (50 items per page by default).
// With short-lived in-memory caching, repeated tab switching is instant (0ms).
async function fetchAllPages<T>(url: string, params?: Record<string, any>): Promise<T[]> {
  const cacheKey = `pages:${url}:${JSON.stringify(params || {})}`;
  const cached = apiCache.get(cacheKey);
  if (cached && Date.now() < cached.expiry) {
    return cached.data;
  }

  let results: T[] = [];
  let page = 1;
  while (true) {
    const res = await api.get(url, { params: { ...params, page } });
    if (!res.data || res.data.results === undefined) {
      const plainData = Array.isArray(res.data) ? res.data : [];
      apiCache.set(cacheKey, { data: plainData, expiry: Date.now() + 20000 });
      return plainData;
    }
    results = results.concat(res.data.results);
    if (!res.data.next) break;
    page += 1;
  }
  apiCache.set(cacheKey, { data: results, expiry: Date.now() + 20000 });
  return results;
}


export const authApi = {
  login: async (username: string, password: string) => {
    const res = await api.post('/auth/login/', { username, password });
    resetCsrfToken();
    return res.data;
  },
  me: async () => {
    const res = await api.get('/auth/me/');
    return res.data;
  },
  logout: async () => {
    const res = await api.post('/auth/logout/');
    resetCsrfToken();
    return res.data;
  },
  listUsers: async () => {
    const res = await api.get('/auth/list_users/');
    return res.data;
  },
  changePassword: async (newPassword: string) => {
    const res = await api.post('/auth/change_password/', { new_password: newPassword });
    return res.data;
  },
  updateUserPassword: async (userId: number, newPassword: string) => {
    const res = await api.post('/auth/update_user_password/', { user_id: userId, new_password: newPassword });
    return res.data;
  },
};


export const membersApi = {
  list: async (params?: { street?: number | string; search?: string; is_active?: boolean; member_type?: 'RESIDENTIAL' | 'COMMERCIAL' | 'ALL' }) => {
    return fetchAllPages<Member>('/members/', params);
  },
  get: async (id: number) => {
    const res = await api.get(`/members/${id}/`);
    return res.data;
  },
  create: async (data: Partial<Member>) => {
    const res = await api.post('/members/', data);
    return res.data;
  },
  update: async (id: number, data: Partial<Member>) => {
    const res = await api.patch(`/members/${id}/`, data);
    return res.data;
  },
  delete: async (id: number) => {
    const res = await api.delete(`/members/${id}/`);
    return res.data;
  },
  statement: async (id: number, year?: number, month?: number): Promise<MemberStatement> => {
    const res = await api.get(`/members/${id}/statement/`, { params: { year, month } });
    return res.data;
  },
  getZone: async (): Promise<{ polygon: [number, number][] }> => {
    const res = await api.get('/members/zone/');
    return res.data;
  },
  saveZone: async (polygon: [number, number][]): Promise<{ success: boolean; polygon: [number, number][] }> => {
    const res = await api.post('/members/zone/', { polygon });
    return res.data;
  },
};

export const practiceTypesApi = {
  list: async () => {
    return fetchAllPages<PracticeType>('/practice-types/');
  },
};

export const practicesApi = {
  list: async (params?: { year?: number; month?: number; street?: number; member_id?: number; search?: string; date_from?: string; date_to?: string }) => {
    return fetchAllPages<Practice>('/practices/', params);
  },
  create: async (data: { member: number; practice_type: number; year: number; month: number; required_amount: number | string; notes?: string }) => {
    const res = await api.post('/practices/', data);
    return res.data;
  },
  bulkCreateMonth: async (data: { year: number; month: number; practice_type_id: number; required_amount: number | string }) => {
    const res = await api.post('/practices/bulk_create_month/', data);
    return res.data;
  },
  update: async (id: number, data: { practice_type?: number; year?: number; month?: number; required_amount?: number | string; notes?: string }) => {
    const res = await api.patch(`/practices/${id}/`, data);
    return res.data;
  },
  delete: async (id: number) => {
    const res = await api.delete(`/practices/${id}/`);
    return res.data;
  },
};

export const paymentsApi = {
  list: async (params?: { member_id?: number; practice_id?: number; street?: number; year?: number; month?: number; date_from?: string; date_to?: string }) => {
    return fetchAllPages<any>('/payments/', params);
  },
  create: async (data: { practice: number; amount: number | string; payment_date?: string; payment_method: string; notes?: string }) => {
    const res = await api.post('/payments/', data);
    return res.data;
  },
  void: async (id: number, reason: string) => {
    const res = await api.post(`/payments/${id}/void_payment/`, { reason });
    return res.data;
  },
};

export const receiptsApi = {
  list: async (params?: { status?: string; year?: number; month?: number; street?: number; search?: string; date_from?: string; date_to?: string }) => {
    return fetchAllPages<Receipt>('/receipts/', params);
  },
  update: async (id: number, data: Partial<Receipt>) => {
    const res = await api.patch(`/receipts/${id}/`, data);
    return res.data;
  },
  markDelivered: async (id: number) => {
    const res = await api.post(`/receipts/${id}/mark_delivered/`);
    return res.data;
  },
  markReceived: async (id: number) => {
    const res = await api.post(`/receipts/${id}/mark_received/`);
    return res.data;
  },
  uploadImage: async (id: number, file: File) => {
    const formData = new FormData();
    formData.append('receipt_image', file);
    const res = await api.patch(`/receipts/${id}/`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
};

export const expensesApi = {
  list: async (params?: { year?: number; month?: number; date_from?: string; date_to?: string }) => {
    return fetchAllPages<any>('/expenses/', params);
  },
  create: async (formData: FormData) => {
    const res = await api.post('/expenses/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
};

export const financialApi = {
  transactions: async (params?: { type?: string; year?: number; month?: number; member_id?: number; date_from?: string; date_to?: string }) => {
    return fetchAllPages<any>('/financial-transactions/', params);
  },
  recordManualOverpayment: async (data: { amount: number | string; source_name: string; payment_method: string; description?: string; transaction_date?: string }) => {
    const res = await api.post('/financial-transactions/record_manual_overpayment/', data);
    return res.data;
  },
};

export const reportsApi = {
  dashboard: async (year: number, month: number): Promise<DashboardData> => {
    const cacheKey = `rep:dash:${year}:${month}`;
    const cached = apiCache.get(cacheKey);
    if (cached && Date.now() < cached.expiry) return cached.data;
    const res = await api.get('/reports/dashboard/', { params: { year, month } });
    apiCache.set(cacheKey, { data: res.data, expiry: Date.now() + 20000 });
    return res.data;
  },
  streets: async (year: number, month: number): Promise<{ year: number; month: number; streets: StreetData[] }> => {
    const cacheKey = `rep:streets:${year}:${month}`;
    const cached = apiCache.get(cacheKey);
    if (cached && Date.now() < cached.expiry) return cached.data;
    const res = await api.get('/reports/streets/', { params: { year, month } });
    apiCache.set(cacheKey, { data: res.data, expiry: Date.now() + 20000 });
    return res.data;
  },

  commercial: async (params?: { year?: number | string; month?: number | string; date_from?: string; date_to?: string; search?: string }): Promise<CommercialReportResponse> => {
    const res = await api.get('/reports/commercial/', { params });
    return res.data;
  },
  exportExcelUrl: (year: number, month: number, street?: number | string) => {
    const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
    const base = `${apiBase}/reports/export_excel/?year=${year}&month=${month}`;
    return street ? `${base}&street=${street}` : base;
  },
  backupExportUrl: () => {
    const apiBase = import.meta.env.VITE_API_BASE_URL || '/api';
    return `${apiBase}/reports/backup_export/`;
  },
  backupInspect: async (file: File): Promise<BackupInspectResult> => {
    const formData = new FormData();
    formData.append('backup_file', file);
    const res = await api.post('/reports/backup_inspect/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
  backupRestore: async (file: File, confirmPhrase: string) => {
    const formData = new FormData();
    formData.append('backup_file', file);
    formData.append('confirm_phrase', confirmPhrase);
    const res = await api.post('/reports/backup_restore/', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return res.data;
  },
};

export const auditLogsApi = {
  list: async () => {
    return fetchAllPages<any>('/audit-logs/');
  },
};

export const deliveryApi = {
  list: async (params?: {
    year?: number;
    month?: number;
    status?: string;
    search?: string;
    street?: number | string;
    member_type?: string;
    flat?: number | boolean;
  }): Promise<DeliveryStop[]> => {
    const res = await api.get('/delivery-stops/', { params });
    const data = Array.isArray(res.data) ? res.data : (res.data?.results || []);
    return Array.isArray(data) ? data : [];
  },
  create: async (data: {
    member: number;
    year: number;
    month: number;
    position?: number;
    custom_amount?: number | string;
    custom_receipt_number?: string;
    notes?: string;
    merge_with_guard?: boolean;
  }): Promise<DeliveryStop> => {
    const res = await api.post('/delivery-stops/', data);
    return res.data;
  },
  update: async (id: number, data: Partial<DeliveryStop>): Promise<DeliveryStop> => {
    const res = await api.patch(`/delivery-stops/${id}/`, data);
    return res.data;
  },
  bulkAdd: async (data: {
    year: number;
    month: number;
    source: 'receipts' | 'all';
    street?: number | string;
    member_type?: string;
    auto_merge_guards?: boolean;
  }): Promise<{ added_count: number; message: string }> => {
    const res = await api.post('/delivery-stops/bulk_add/', data);
    return res.data;
  },
  clearRoute: async (data: { year: number; month: number }): Promise<{ success: boolean; message: string; deleted_count: number }> => {
    const res = await api.post('/delivery-stops/clear_route/', data);
    return res.data;
  },
  reorder: async (ids: number[]): Promise<{ success: boolean; message?: string }> => {
    const res = await api.post('/delivery-stops/reorder/', { ids });
    return res.data;
  },
  move: async (id: number, data: { to?: 'top' | 'up' | 'down' | 'bottom'; position?: number }): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/move/`, data);
    return res.data;
  },
  deliver: async (id: number, data?: { sync_receipt?: boolean; notes?: string }): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/deliver/`, data || {});
    return res.data;
  },
  undoDelivery: async (id: number): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/undo_delivery/`);
    return res.data;
  },
  merge: async (id: number, data: { member_ids?: number[]; stop_ids?: number[] }): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/merge/`, data);
    return res.data;
  },
  unmerge: async (id: number, data?: { child_id?: number }): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/unmerge/`, data || {});
    return res.data;
  },
  makePrimary: async (id: number, data?: { new_primary_id?: number }): Promise<DeliveryStop> => {
    const res = await api.post(`/delivery-stops/${id}/make_primary/`, data || {});
    return res.data;
  },
  autoMergeGuard: async (data: {
    year: number;
    month: number;
    dry_run?: boolean;
  }): Promise<DeliveryAutoMergeResponse> => {
    const res = await api.post('/delivery-stops/auto_merge_guard/', data);
    return res.data;
  },
  templates: async (): Promise<RouteTemplate[]> => {
    const res = await api.get('/delivery-stops/templates/');
    return res.data;
  },
  saveTemplate: async (data: {
    year: number;
    month: number;
    name?: string;
    description?: string;
  }): Promise<RouteTemplate> => {
    const res = await api.post('/delivery-stops/save_template/', data);
    return res.data;
  },
  applyTemplate: async (data: {
    year: number;
    month: number;
    template_id?: number;
    source_year?: number;
    source_month?: number;
  }): Promise<{ success: boolean; message: string; stops_count: number }> => {
    const res = await api.post('/delivery-stops/apply_template/', data);
    return res.data;
  },
  deleteTemplate: async (templateId: number): Promise<{ success: boolean; message: string }> => {
    const res = await api.delete(`/delivery-stops/templates/${templateId}/`);
    return res.data;
  },
  delete: async (id: number): Promise<void> => {
    await api.delete(`/delivery-stops/${id}/`);
  },
};

export default api;