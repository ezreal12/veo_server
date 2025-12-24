// lib/types/user.ts
import type { AuditLog } from './audit';

export interface User {
  id: string;
  name: string;
  email: string;
  phone?: string;
  emailVerified: boolean;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  notes?: string;
  createdAt: string;
  lastLoginAt?: string;
}

export interface UserDetail extends User {
  credits: {
    current: number;
    monthlyUsed: number;
    totalEarned: number;
  };
  activity: {
    videosThisMonth: number;
    paymentsThisMonth: number;
    paymentCountThisMonth: number;
    lastVideoAt?: string;
    lastPaymentAt?: string;
  };
  recentLogs: AuditLog[];
}

export interface UserListResponse {
  data: User[];
  total: number;
  page: number;
  limit: number;
}

export interface UserFilters {
  search?: string;
  status?: string;
  role?: string;
  sortBy?: 'createdAt' | 'credits' | 'lastLoginAt';
  sortOrder?: 'asc' | 'desc';
}

export interface UserFormData {
  name: string;
  email: string;
  phone?: string;
  role: 'user' | 'admin';
  status: 'active' | 'inactive' | 'suspended';
  notes?: string;
}
