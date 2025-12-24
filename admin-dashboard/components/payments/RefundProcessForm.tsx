// components/payments/RefundProcessForm.tsx
'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { processRefund } from '@/lib/api/payments';
import type { Payment } from '@/lib/types/payment';

const refundSchema = z.object({
  approved: z.boolean(),
  notes: z.string().optional(),
});

type RefundFormData = z.infer<typeof refundSchema>;

interface RefundProcessFormProps {
  payment: Payment | null;
  isOpen: boolean;
  onClose: () => void;
  onSuccess?: () => void;
}

export function RefundProcessForm({ payment, isOpen, onClose, onSuccess }: RefundProcessFormProps) {
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<RefundFormData>({
    resolver: zodResolver(refundSchema),
    defaultValues: {
      approved: true,
      notes: '',
    },
  });

  const onSubmit = async (data: RefundFormData) => {
    if (!payment) return;

    setIsLoading(true);
    try {
      await processRefund(payment.id, data.approved, data.notes);

      toast.success(
        data.approved
          ? '환불이 승인되었습니다'
          : '환불이 거부되었습니다'
      );
      reset();
      onClose();
      onSuccess?.();
    } catch (error: any) {
      toast.error(error.response?.data?.message || '환불 처리에 실패했습니다');
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen || !payment) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black bg-opacity-50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-lg">
        <h2 className="text-xl font-bold mb-4">환불 처리</h2>

        <div className="mb-6 rounded-lg bg-gray-50 p-4">
          <p className="text-sm text-gray-600">결제 ID</p>
          <p className="font-mono text-sm">{payment.id}</p>

          <p className="text-sm text-gray-600 mt-3">사용자</p>
          <p>{payment.userName}</p>

          <p className="text-sm text-gray-600 mt-3">금액</p>
          <p className="text-lg font-bold">${payment.amount.toFixed(2)}</p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
          <div>
            <label className="block text-sm font-medium mb-2">환불 여부</label>
            <div className="space-y-2">
              <label className="flex items-center">
                <input
                  type="radio"
                  {...register('approved')}
                  value="true"
                  defaultChecked={true}
                  className="mr-2"
                  disabled={isLoading}
                />
                <span className="text-sm">승인 (환불 진행)</span>
              </label>
              <label className="flex items-center">
                <input
                  type="radio"
                  {...register('approved')}
                  value="false"
                  className="mr-2"
                  disabled={isLoading}
                />
                <span className="text-sm">거부 (환불 취소)</span>
              </label>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium mb-1">메모</label>
            <textarea
              {...register('notes')}
              placeholder="환불 사유나 관리자 메모..."
              disabled={isLoading}
              className="w-full px-3 py-2 border rounded-md text-sm"
              rows={3}
            />
            {errors.notes && (
              <p className="text-red-600 text-sm mt-1">{errors.notes.message}</p>
            )}
          </div>

          <div className="flex gap-2 justify-end">
            <Button
              type="button"
              onClick={onClose}
              disabled={isLoading}
              className="border border-gray-300 bg-white text-gray-700 hover:bg-gray-50"
            >
              취소
            </Button>
            <Button
              type="submit"
              disabled={isLoading}
              className="bg-blue-600 text-white hover:bg-blue-700"
            >
              {isLoading ? (
                <>
                  <LoadingSpinner />
                  <span className="ml-2">처리 중...</span>
                </>
              ) : (
                '환불 처리'
              )}
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
