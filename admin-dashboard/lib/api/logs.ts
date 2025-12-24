import api from './client';
import type { AuditLogListResponse } from '@/lib/types/audit';

export async function getLogs(page: number = 1, limit: number = 10): Promise<AuditLogListResponse> {
  const offset = (page - 1) * limit;
  const response = await api.get('/admin/actions/history', {
    params: { limit, offset },
  });
  return response.data;
}
