// components/users/UserTable.tsx
'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import type { User } from '@/lib/types/user';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';

interface UserTableProps {
  users: User[];
  onRowClick: (user: User) => void;
  isLoading?: boolean;
}

export function UserTable({ users, onRowClick, isLoading }: UserTableProps) {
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

  if (isLoading) {
    return <div className="text-center py-8">로딩 중...</div>;
  }

  if (users.length === 0) {
    return <div className="text-center py-8 text-gray-600">사용자가 없습니다</div>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>ID</TableHead>
            <TableHead>이름</TableHead>
            <TableHead>이메일</TableHead>
            <TableHead>상태</TableHead>
            <TableHead>크레딧</TableHead>
            <TableHead>가입일</TableHead>
            <TableHead>작업</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {users.map((user) => (
            <TableRow key={user.id} className="cursor-pointer hover:bg-gray-50">
              <TableCell>{user.id}</TableCell>
              <TableCell>{user.name}</TableCell>
              <TableCell>{user.email}</TableCell>
              <TableCell>
                <span className={`px-2 py-1 rounded text-sm ${statusColor[user.status]}`}>
                  {statusLabel[user.status]}
                </span>
              </TableCell>
              <TableCell className="text-right">
                {/* 크레딧은 Detail에서 표시 */}
                -
              </TableCell>
              <TableCell>
                {format(new Date(user.createdAt), 'yyyy-MM-dd', { locale: ko })}
              </TableCell>
              <TableCell>
                <button
                  onClick={() => onRowClick(user)}
                  className="text-blue-600 hover:underline"
                >
                  보기
                </button>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
