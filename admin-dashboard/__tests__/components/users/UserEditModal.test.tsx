// __tests__/components/users/UserEditModal.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { UserEditModal } from '@/components/users/UserEditModal';
import type { UserDetail } from '@/lib/types/user';

jest.mock('@/lib/api/users', () => ({
  updateUser: jest.fn().mockResolvedValue({
    id: '1',
    name: 'Updated User',
    email: 'updated@example.com',
  }),
}));

jest.mock('sonner', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

const mockUser: UserDetail = {
  id: '1',
  name: 'Test User',
  email: 'test@example.com',
  emailVerified: true,
  role: 'user',
  status: 'active',
  phone: '010-1234-5678',
  createdAt: '2025-01-01T00:00:00Z',
  credits: {
    current: 1000,
    monthlyUsed: 500,
    totalEarned: 2000,
  },
  activity: {
    videosThisMonth: 5,
    paymentsThisMonth: 2,
    paymentCountThisMonth: 2,
  },
  recentLogs: [],
};

describe('UserEditModal', () => {
  it('should not render when isOpen is false', () => {
    const { container } = render(
      <UserEditModal
        user={mockUser}
        isOpen={false}
        onClose={jest.fn()}
        onSuccess={jest.fn()}
      />
    );

    expect(container.firstChild).toBeNull();
  });

  it('should render form when isOpen is true', () => {
    render(
      <UserEditModal
        user={mockUser}
        isOpen={true}
        onClose={jest.fn()}
        onSuccess={jest.fn()}
      />
    );

    expect(screen.getByText('회원 정보 수정')).toBeInTheDocument();
    expect(screen.getByDisplayValue('Test User')).toBeInTheDocument();
    expect(screen.getByDisplayValue('test@example.com')).toBeInTheDocument();
  });

  it('should call onClose when cancel button is clicked', () => {
    const handleClose = jest.fn();
    render(
      <UserEditModal
        user={mockUser}
        isOpen={true}
        onClose={handleClose}
        onSuccess={jest.fn()}
      />
    );

    fireEvent.click(screen.getByText('취소'));
    expect(handleClose).toHaveBeenCalled();
  });
});
