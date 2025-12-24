// __tests__/components/users/UserDetailCard.test.tsx
import { render, screen } from '@testing-library/react';
import { UserDetailCard } from '@/components/users/UserDetailCard';
import type { UserDetail } from '@/lib/types/user';

const mockUser: UserDetail = {
  id: '1',
  name: 'Test User',
  email: 'test@example.com',
  emailVerified: true,
  role: 'user',
  status: 'active',
  phone: '010-1234-5678',
  notes: 'Test note',
  createdAt: '2025-01-01T00:00:00Z',
  lastLoginAt: '2025-01-20T10:30:00Z',
  credits: {
    current: 1000,
    monthlyUsed: 500,
    totalEarned: 2000,
  },
  activity: {
    videosThisMonth: 5,
    paymentsThisMonth: 2,
    paymentCountThisMonth: 2,
    lastVideoAt: '2025-01-20T09:00:00Z',
    lastPaymentAt: '2025-01-19T15:30:00Z',
  },
  recentLogs: [],
};

describe('UserDetailCard', () => {
  it('should render user details', () => {
    render(
      <UserDetailCard user={mockUser} onEditClick={jest.fn()} />
    );

    expect(screen.getByText('Test User')).toBeInTheDocument();
    expect(screen.getByText('test@example.com')).toBeInTheDocument();
    expect(screen.getByText('활성')).toBeInTheDocument();
  });

  it('should render edit button', () => {
    const handleEdit = jest.fn();
    render(
      <UserDetailCard user={mockUser} onEditClick={handleEdit} />
    );

    const editButton = screen.getByText('수정');
    expect(editButton).toBeInTheDocument();
  });

  it('should display user notes', () => {
    render(
      <UserDetailCard user={mockUser} onEditClick={jest.fn()} />
    );

    expect(screen.getByText('Test note')).toBeInTheDocument();
  });
});
