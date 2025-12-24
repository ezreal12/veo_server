// app/(dashboard)/dashboard/page.tsx
'use client';

import { PageContainer } from '@/components/common/PageContainer';
import { KPICard } from '@/components/dashboard/KPICard';
import { RevenueChart } from '@/components/dashboard/RevenueChart';
import { UserGrowthChart } from '@/components/dashboard/UserGrowthChart';

// 더미 데이터 (실제로는 API에서 불러옴)
const kpiData = {
  totalUsers: 1250,
  activeUsers: 945,
  totalRevenue: 12450.50,
  totalVideos: 5630,
};

const revenueData = [
  { date: '1월 1주', revenue: 1200, credits: 1500 },
  { date: '1월 2주', revenue: 1800, credits: 2100 },
  { date: '1월 3주', revenue: 2100, credits: 2400 },
  { date: '1월 4주', revenue: 2800, credits: 3200 },
];

const userGrowthData = [
  { month: '10월', newUsers: 150, activeUsers: 800 },
  { month: '11월', newUsers: 200, activeUsers: 900 },
  { month: '12월', newUsers: 250, activeUsers: 945 },
  { month: '1월', newUsers: 300, activeUsers: 1050 },
];

export default function DashboardPage() {
  return (
    <PageContainer
      title="대시보드"
      description="VEO Server의 주요 지표와 실시간 통계를 확인합니다."
    >
      <div className="space-y-6">
        {/* KPI 카드 */}
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          <KPICard
            title="총 사용자"
            value={kpiData.totalUsers}
            trend={{ value: 12, isPositive: true }}
            color="blue"
            icon="👥"
          />
          <KPICard
            title="활성 사용자"
            value={kpiData.activeUsers}
            trend={{ value: 8, isPositive: true }}
            color="green"
            icon="✅"
          />
          <KPICard
            title="총 매출"
            value={kpiData.totalRevenue}
            unit="$"
            trend={{ value: 15, isPositive: true }}
            color="purple"
            icon="💰"
          />
          <KPICard
            title="생성된 비디오"
            value={kpiData.totalVideos}
            trend={{ value: 22, isPositive: true }}
            color="red"
            icon="🎬"
          />
        </div>

        {/* 차트 */}
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <RevenueChart data={revenueData} />
          <UserGrowthChart data={userGrowthData} />
        </div>

        {/* 최근 활동 */}
        <div className="rounded-lg border bg-white p-6 shadow-sm">
          <h3 className="text-lg font-bold mb-4">최근 활동</h3>
          <div className="space-y-2">
            <div className="flex justify-between text-sm">
              <span>마지막 비디오 생성:</span>
              <span className="text-gray-600">2분 전</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>마지막 결제:</span>
              <span className="text-gray-600">5분 전</span>
            </div>
            <div className="flex justify-between text-sm">
              <span>마지막 사용자 가입:</span>
              <span className="text-gray-600">12분 전</span>
            </div>
          </div>
        </div>
      </div>
    </PageContainer>
  );
}
