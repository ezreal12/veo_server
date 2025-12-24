// components/credits/CreditAdjustmentForm.tsx
'use client';

import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { toast } from 'sonner';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { LoadingSpinner } from '@/components/common/LoadingSpinner';
import { adjustCredit } from '@/lib/api/credits';

const creditAdjustmentSchema = z.object({
  userId: z.string().min(1, '사용자 ID를 입력하세요'),
  amount: z.number().min(1, '조정 금액을 입력하세요'),
  reason: z.enum(['purchase', 'usage', 'reward', 'penalty', 'refund']),
  notes: z.string().optional(),
});

type CreditAdjustmentFormData = z.infer<typeof creditAdjustmentSchema>;

interface CreditAdjustmentFormProps {
  onSuccess?: () => void;
}

export function CreditAdjustmentForm({ onSuccess }: CreditAdjustmentFormProps) {
  const [isLoading, setIsLoading] = useState(false);

  const {
    register,
    handleSubmit,
    formState: { errors },
    reset,
  } = useForm<CreditAdjustmentFormData>({
    resolver: zodResolver(creditAdjustmentSchema),
  });

  const onSubmit = async (data: CreditAdjustmentFormData) => {
    setIsLoading(true);
    try {
      await adjustCredit(data);
      toast.success('크레딧이 조정되었습니다');
      reset();
      onSuccess?.();
    } catch (error: any) {
      toast.error(error?.response?.data?.message || '크레딧 조정에 실패했습니다');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="rounded-lg border bg-white p-6 shadow-sm">
      <h3 className="text-lg font-bold mb-4">크레딧 수동 조정</h3>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4 max-w-md">
        <div>
          <label className="block text-sm font-medium mb-1">사용자 ID</label>
          <Input
            {...register('userId')}
            placeholder="사용자 ID"
            disabled={isLoading}
          />
          {errors.userId && (
            <p className="text-red-600 text-sm mt-1">{errors.userId.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">조정 금액</label>
          <Input
            {...register('amount', { valueAsNumber: true })}
            type="number"
            placeholder="예: 100"
            disabled={isLoading}
          />
          {errors.amount && (
            <p className="text-red-600 text-sm mt-1">{errors.amount.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">조정 사유</label>
          <select
            {...register('reason')}
            disabled={isLoading}
            className="w-full px-3 py-2 border rounded-md text-sm"
          >
            <option value="purchase">구매</option>
            <option value="usage">사용</option>
            <option value="reward">보상</option>
            <option value="penalty">페널티</option>
            <option value="refund">환불</option>
          </select>
          {errors.reason && (
            <p className="text-red-600 text-sm mt-1">{errors.reason.message}</p>
          )}
        </div>

        <div>
          <label className="block text-sm font-medium mb-1">메모 (선택)</label>
          <textarea
            {...register('notes')}
            placeholder="조정 사유 메모..."
            disabled={isLoading}
            className="w-full px-3 py-2 border rounded-md text-sm"
            rows={2}
          />
        </div>

        <Button
          type="submit"
          disabled={isLoading}
          className="bg-blue-600 hover:bg-blue-700 w-full"
        >
          {isLoading ? (
            <>
              <LoadingSpinner />
              <span className="ml-2">조정 중...</span>
            </>
          ) : (
            '크레딧 조정'
          )}
        </Button>
      </form>
    </div>
  );
}
