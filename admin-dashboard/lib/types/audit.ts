// lib/types/audit.ts
export interface AuditLog {
  id: string;
  adminId: string;
  adminName: string;
  action: 'create' | 'update' | 'delete' | 'approve' | 'reject';
  resourceType: 'user' | 'credit' | 'payment' | 'admin';
  resourceId: string;
  changes?: Array<{
    field: string;
    oldValue: any;
    newValue: any;
  }>;
  reason?: string;
  ipAddress?: string;
  userAgent?: string;
  createdAt: string;
}

export interface AuditLogListResponse {
  data: AuditLog[];
  total: number;
  page: number;
  limit: number;
}
