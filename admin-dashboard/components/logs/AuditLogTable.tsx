// components/logs/AuditLogTable.tsx
'use client';

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import type { AuditLog } from '@/lib/types/audit';
import { format } from 'date-fns';
import { ko } from 'date-fns/locale';

interface AuditLogTableProps {
  logs: AuditLog[];
  isLoading?: boolean;
}

export function AuditLogTable({ logs, isLoading }: AuditLogTableProps) {
  const actionLabel: Record<string, string> = {
    create: '생성',
    update: '수정',
    delete: '삭제',
    approve: '승인',
    reject: '거부',
  };

  const actionColor: Record<string, string> = {
    create: 'text-green-600',
    update: 'text-blue-600',
    delete: 'text-red-600',
    approve: 'text-green-600',
    reject: 'text-red-600',
  };

  if (isLoading) {
    return <div className="text-center py-8">로딩 중...</div>;
  }

  if (logs.length === 0) {
    return <div className="text-center py-8 text-gray-600">감사 로그가 없습니다</div>;
  }

  return (
    <div className="border rounded-lg overflow-hidden">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead>시간</TableHead>
            <TableHead>관리자</TableHead>
            <TableHead>작업</TableHead>
            <TableHead>대상</TableHead>
            <TableHead>변경 내용</TableHead>
            <TableHead>IP 주소</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {logs.map((log) => (
            <TableRow key={log.id}>
              <TableCell className="text-sm whitespace-nowrap">
                {format(new Date(log.createdAt), 'yyyy-MM-dd HH:mm:ss', { locale: ko })}
              </TableCell>
              <TableCell>
                <div>
                  <p className="font-medium">{log.adminName}</p>
                  <p className="text-sm text-gray-600">{log.adminId}</p>
                </div>
              </TableCell>
              <TableCell>
                <span className={`font-medium ${actionColor[log.action] || 'text-gray-600'}`}>
                  {actionLabel[log.action] || log.action}
                </span>
              </TableCell>
              <TableCell>
                <div>
                  <p className="font-mono text-sm">{log.resourceType}</p>
                  <p className="text-sm text-gray-600">{log.resourceId?.slice(0, 12)}...</p>
                </div>
              </TableCell>
              <TableCell>
                {log.changes && log.changes.length > 0 ? (
                  <details className="cursor-pointer">
                    <summary className="text-sm text-blue-600 hover:underline">
                      {log.changes.length}개 항목 변경
                    </summary>
                    <div className="mt-2 space-y-1 text-xs">
                      {log.changes.map((change, idx) => (
                        <div key={idx} className="p-2 bg-gray-100 rounded">
                          <p className="font-mono">{change.field}:</p>
                          <p className="text-red-600">- {String(change.oldValue)}</p>
                          <p className="text-green-600">+ {String(change.newValue)}</p>
                        </div>
                      ))}
                    </div>
                  </details>
                ) : (
                  <span className="text-gray-600">-</span>
                )}
              </TableCell>
              <TableCell className="text-sm font-mono">{log.ipAddress || '-'}</TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
