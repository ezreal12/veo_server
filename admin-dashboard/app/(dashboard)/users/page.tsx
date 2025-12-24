// app/(dashboard)/users/page.tsx
'use client';

import { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { UserTable } from '@/components/users/UserTable';
import { UserListFilters } from '@/components/users/UserListFilters';
import { UserListHeader } from '@/components/users/UserListHeader';
import { PageContainer } from '@/components/common/PageContainer';
import { getUsers } from '@/lib/api/users';
import type { User, UserFilters } from '@/lib/types/user';
import { handleApiError } from '@/lib/utils/errorHandler';

export default function UsersPage() {
  const router = useRouter();
  const [users, setUsers] = useState<User[]>([]);
  const [totalUsers, setTotalUsers] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [currentPage, setCurrentPage] = useState(1);
  const [filters, setFilters] = useState<UserFilters>({});
  const pageSize = 10;

  const fetchUsers = async (page: number, appliedFilters: UserFilters) => {
    setIsLoading(true);
    try {
      const response = await getUsers(page, appliedFilters);
      setUsers(response.data);
      setTotalUsers(response.total);
    } catch (error) {
      handleApiError(error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchUsers(currentPage, filters);
  }, [currentPage, filters]);

  const handleFilterChange = (newFilters: UserFilters) => {
    setFilters(newFilters);
    setCurrentPage(1); // 필터 적용 시 첫 페이지로 리셋
  };

  const handleRowClick = (user: User) => {
    router.push(`/users/${user.id}`);
  };

  const totalPages = Math.ceil(totalUsers / pageSize);

  return (
    <PageContainer
      title="회원 관리"
      description="등록된 모든 사용자를 조회하고 관리합니다."
    >
      <UserListFilters onFilterChange={handleFilterChange} />
      <UserListHeader
        totalUsers={totalUsers}
        currentPage={currentPage}
        pageSize={pageSize}
      />
      <UserTable users={users} onRowClick={handleRowClick} isLoading={isLoading} />

      {/* 페이지네이션 */}
      <div className="mt-6 flex justify-center gap-2">
        <button
          onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
          disabled={currentPage === 1}
          className="px-4 py-2 border rounded hover:bg-gray-100 disabled:opacity-50"
        >
          이전
        </button>
        <div className="flex items-center gap-2">
          <span className="text-sm">
            페이지 {currentPage} / {totalPages}
          </span>
        </div>
        <button
          onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
          disabled={currentPage === totalPages}
          className="px-4 py-2 border rounded hover:bg-gray-100 disabled:opacity-50"
        >
          다음
        </button>
      </div>
    </PageContainer>
  );
}
