// components/users/UserDetailCard.tsx
'use client';

import type { UserDetail } from '@/lib/types/user';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';

interface UserDetailCardProps {
  user: UserDetail;
  onEditClick: () => void;
}

export function UserDetailCard({ user, onEditClick }: UserDetailCardProps) {
  const statusLabel = {
    active: '활성',
    inactive: '비활성',
    suspended: '정지',
  };

  const statusColor = {
    active: 'bg-green-100 text-green-800',
    inactive: 'bg-gray-100 text-gray-800',
    suspended: 'bg-red-100 text-red-800',
  };

  return (
    <div className="rounded-lg border bg-white p-6 shadow-sm">
      <div className="mb-4 flex items-center justify-between">
        <h2 className="text-2xl font-bold">{user.name}</h2>
        <button
          onClick={onEditClick}
          className="rounded bg-blue-600 px-4 py-2 text-white hover:bg-blue-700"
        >
          수정
        </button>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div>
          <p className="text-sm text-gray-600">ID</p>
          <p className="font-mono text-sm">{user.id}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">이메일</p>
          <p>{user.email}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">역할</p>
          <p>{user.role === 'admin' ? '관리자' : '사용자'}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">상태</p>
          <span className={`inline-block rounded px-2 py-1 text-sm ${statusColor[user.status]}`}>
            {statusLabel[user.status]}
          </span>
        </div>
        <div>
          <p className="text-sm text-gray-600">이메일 인증</p>
          <p>{user.emailVerified ? '✅ 인증됨' : '❌ 미인증'}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">전화</p>
          <p>{user.phone || '-'}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">가입일</p>
          <p>{format(new Date(user.createdAt), 'yyyy-MM-dd HH:mm:ss', { locale: ko })}</p>
        </div>
        <div>
          <p className="text-sm text-gray-600">마지막 로그인</p>
          <p>{user.lastLoginAt ? format(new Date(user.lastLoginAt), 'yyyy-MM-dd HH:mm:ss', { locale: ko }) : '-'}</p>
        </div>
      </div>

      {user.notes && (
        <div className="mt-6 rounded bg-gray-50 p-4">
          <p className="text-sm font-medium text-gray-600">메모</p>
          <p className="mt-1">{user.notes}</p>
        </div>
      )}
    </div>
  );
}
