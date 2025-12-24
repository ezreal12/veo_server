// components/users/UserActivityCard.tsx
'use client';

import type { UserDetail } from '@/lib/types/user';

interface UserActivityCardProps {
  user: UserDetail;
}

export function UserActivityCard({ user }: UserActivityCardProps) {
  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">보유 크레딧</p>
        <p className="text-3xl font-bold">{user.credits.current.toLocaleString()}</p>
      </div>

      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">이달 사용 크레딧</p>
        <p className="text-3xl font-bold text-red-600">{user.credits.monthlyUsed.toLocaleString()}</p>
      </div>

      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">누적 적립 크레딧</p>
        <p className="text-3xl font-bold text-green-600">{user.credits.totalEarned.toLocaleString()}</p>
      </div>

      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">이달 생성 비디오</p>
        <p className="text-3xl font-bold">{user.activity.videosThisMonth}</p>
      </div>

      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">이달 결제 횟수</p>
        <p className="text-3xl font-bold">{user.activity.paymentCountThisMonth}</p>
      </div>

      <div className="rounded-lg border bg-white p-6 shadow-sm">
        <p className="text-sm text-gray-600">마지막 활동</p>
        <p className="text-sm">비디오: {user.activity.lastVideoAt ? '진행중' : '없음'}</p>
        <p className="text-sm">결제: {user.activity.lastPaymentAt ? '진행중' : '없음'}</p>
      </div>
    </div>
  );
}
