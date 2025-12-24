// app/(dashboard)/users/[id]/page.tsx
'use client';

import { useEffect, useState } from 'react';
import { useRouter, useParams } from 'next/navigation';
import { PageContainer } from '@/components/common/PageContainer';
import { UserDetailCard } from '@/components/users/UserDetailCard';
import { UserActivityCard } from '@/components/users/UserActivityCard';
import { UserEditModal } from '@/components/users/UserEditModal';
import { getUser } from '@/lib/api/users';
import type { UserDetail } from '@/lib/types/user';
import { handleApiError } from '@/lib/utils/errorHandler';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';

export default function UserDetailPage() {
  const router = useRouter();
  const params = useParams();
  const userId = params.id as string;

  const [user, setUser] = useState<UserDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [showEditModal, setShowEditModal] = useState(false);

  useEffect(() => {
    const fetchUser = async () => {
      try {
        const data = await getUser(userId);
        setUser(data);
      } catch (error) {
        handleApiError(error);
      } finally {
        setIsLoading(false);
      }
    };

    fetchUser();
  }, [userId]);

  if (isLoading) {
    return (
      <PageContainer title="회원 상세">
        <div className="flex justify-center py-12">
          <LoadingSpinner />
        </div>
      </PageContainer>
    );
  }

  if (!user) {
    return (
      <PageContainer title="회원 상세">
        <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-800">
          사용자를 찾을 수 없습니다.
        </div>
      </PageContainer>
    );
  }

  return (
    <PageContainer title={`${user.name} - 회원 상세`}>
      <div className="mb-6">
        <button
          onClick={() => router.back()}
          className="text-blue-600 hover:underline"
        >
          ← 목록으로 돌아가기
        </button>
      </div>

      <div className="space-y-6">
        <UserDetailCard user={user} onEditClick={() => setShowEditModal(true)} />
        <UserActivityCard user={user} />
      </div>

      {/* 수정 모달 */}
      <UserEditModal
        user={user}
        isOpen={showEditModal}
        onClose={() => setShowEditModal(false)}
        onSuccess={(updatedUser) => setUser(updatedUser)}
      />
    </PageContainer>
  );
}
