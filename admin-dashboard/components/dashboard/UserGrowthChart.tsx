// components/dashboard/UserGrowthChart.tsx
'use client';

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';

interface UserGrowthData {
  month: string;
  newUsers: number;
  activeUsers: number;
}

interface UserGrowthChartProps {
  data: UserGrowthData[];
}

export function UserGrowthChart({ data }: UserGrowthChartProps) {
  return (
    <div className="rounded-lg border bg-white p-6 shadow-sm">
      <h3 className="text-lg font-bold mb-4">사용자 증가 추이</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="month" />
          <YAxis />
          <Tooltip formatter={(value) => (typeof value === 'number' ? value.toLocaleString() : value)} />
          <Legend />
          <Bar dataKey="newUsers" fill="#8b5cf6" name="신규 사용자" />
          <Bar dataKey="activeUsers" fill="#06b6d4" name="활성 사용자" />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
