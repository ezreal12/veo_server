// components/users/UserListHeader.tsx
'use client';

interface UserListHeaderProps {
  totalUsers: number;
  currentPage: number;
  pageSize: number;
}

export function UserListHeader({ totalUsers, currentPage, pageSize }: UserListHeaderProps) {
  const startNo = (currentPage - 1) * pageSize + 1;
  const endNo = Math.min(currentPage * pageSize, totalUsers);

  return (
    <div className="mb-4 flex justify-between items-center">
      <h1 className="text-2xl font-bold">회원 관리</h1>
      <div className="text-sm text-gray-600">
        전체 {totalUsers}명 중 {startNo}-{endNo}명 표시
      </div>
    </div>
  );
}
