// lib/utils/validation.ts
import { z } from 'zod';

export const loginSchema = z.object({
  email: z.string().email('유효한 이메일을 입력하세요'),
  password: z.string().min(6, '비밀번호는 최소 6자 이상입니다'),
});

export type LoginFormData = z.infer<typeof loginSchema>;

// 사용자 편집 스키마
export const userEditSchema = z.object({
  name: z.string().min(1, '이름을 입력하세요'),
  email: z.string().email('유효한 이메일을 입력하세요'),
  phone: z.string().optional(),
  role: z.enum(['user', 'admin']),
  status: z.enum(['active', 'inactive', 'suspended']),
  notes: z.string().optional(),
});

export type UserEditFormData = z.infer<typeof userEditSchema>;
