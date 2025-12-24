// components/users/UserEditModal.tsx
'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { toast } from 'sonner';
import { updateUser } from '@/lib/api/users';
import { userEditSchema, type UserEditFormData } from '@/lib/utils/validation';
import type { UserDetail } from '@/lib/types/user';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';

interface UserEditModalProps {
  user: UserDetail;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: (updatedUser: UserDetail) => void;
}

export function UserEditModal({ user, isOpen, onClose, onSuccess }: UserEditModalProps) {
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<UserEditFormData>({
    resolver: zodResolver(userEditSchema),
    defaultValues: {
      name: user.name,
      email: user.email,
      phone: user.phone,
      role: user.role,
      status: user.status,
      notes: user.notes,
    },
  });

  const onSubmit = async (data: UserEditFormData) => {
    setIsLoading(true);
    try {
      const updated = await updateUser(user.id, data);
      toast.success('사용자 정보가 수정되었습니다');
      onSuccess(updated as UserDetail);
      onClose();
      reset();
    } catch (error: any) {
      toast.error(
        error.response?.data?.message || '수정에 실패했습니다'
      );
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
        <h2 className="text-xl font-bold mb-4">회원 정보 수정</h2>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          {/* 이름 */}
          <div>
            <label className="block text-sm font-medium mb-1">이름</label>
            <Input
              {...register('name')}
              placeholder="이름"
              disabled={isLoading}
            />
            {errors.name && (
              <p className="text-red-600 text-sm mt-1">{errors.name.message}</p>
            )}
          </div>

          {/* 이메일 */}
          <div>
            <label className="block text-sm font-medium mb-1">이메일</label>
            <Input
              {...register('email')}
              type="email"
              placeholder="example@email.com"
              disabled={isLoading}
            />
            {errors.email && (
              <p className="text-red-600 text-sm mt-1">{errors.email.message}</p>
            )}
          </div>

          {/* 전화번호 */}
          <div>
            <label className="block text-sm font-medium mb-1">전화번호</label>
            <Input
              {...register('phone')}
              placeholder="010-1234-5678"
              disabled={isLoading}
            />
            {errors.phone && (
              <p className="text-red-600 text-sm mt-1">{errors.phone.message}</p>
            )}
          </div>

          {/* 역할 */}
          <div>
            <label className="block text-sm font-medium mb-1">역할</label>
            <select
              {...register('role')}
              disabled={isLoading}
              className="w-full px-3 py-2 border rounded-md text-sm"
            >
              <option value="user">사용자</option>
              <option value="admin">관리자</option>
            </select>
            {errors.role && (
              <p className="text-red-600 text-sm mt-1">{errors.role.message}</p>
            )}
          </div>

          {/* 상태 */}
          <div>
            <label className="block text-sm font-medium mb-1">상태</label>
            <select
              {...register('status')}
              disabled={isLoading}
              className="w-full px-3 py-2 border rounded-md text-sm"
            >
              <option value="active">활성</option>
              <option value="inactive">비활성</option>
              <option value="suspended">정지</option>
            </select>
            {errors.status && (
              <p className="text-red-600 text-sm mt-1">{errors.status.message}</p>
            )}
          </div>

          {/* 메모 */}
          <div>
            <label className="block text-sm font-medium mb-1">메모</label>
            <textarea
              {...register('notes')}
              placeholder="관리자 메모..."
              disabled={isLoading}
              className="w-full px-3 py-2 border rounded-md text-sm"
              rows={3}
            />
            {errors.notes && (
              <p className="text-red-600 text-sm mt-1">{errors.notes.message}</p>
            )}
          </div>

          {/* 버튼 */}
          <div className="flex gap-2 justify-end mt-6">
            <Button
              type="button"
              onClick={onClose}
              disabled={isLoading}
              className="bg-gray-200 text-gray-800 hover:bg-gray-300"
            >
              취소
            </Button>
            <Button
              type="submit"
              disabled={isLoading}
              className="bg-blue-600 hover:bg-blue-700"
            >
              {isLoading ? (
                <>
                  <LoadingSpinner />
                  <span className="ml-2">저장 중...</span>
                </>
              ) : (
                '저장'
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
