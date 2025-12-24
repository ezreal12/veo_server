// __tests__/app/(dashboard)/users/[id]/page.integration.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import UserDetailPage from '@/app/(dashboard)/users/[id]/page';
import type { UserDetail } from '@/lib/types/user';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    back: jest.fn(),
  }),
  useParams: () => ({ id: '1' }),
}));

// Mock sonner
jest.mock('sonner', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

// Mock API
const mockUserDetail: UserDetail = {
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

jest.mock('@/lib/api/users', () => ({
  getUser: jest.fn().mockImplementation(() =>
    Promise.resolve({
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
    })
  ),
  updateUser: jest.fn().mockImplementation(() =>
    Promise.resolve({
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
    })
  ),
}));

describe('UserDetailPage Integration', () => {
  it('should render user detail page with data', async () => {
    render(<UserDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('Test User - 회원 상세')).toBeInTheDocument();
    });

    expect(screen.getByText('Test User')).toBeInTheDocument();
    expect(screen.getByText('test@example.com')).toBeInTheDocument();
  });

  it('should display user activity metrics', async () => {
    render(<UserDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('보유 크레딧')).toBeInTheDocument();
    });

    expect(screen.getByText('1,000')).toBeInTheDocument(); // 보유 크레딧 (formatted)
    expect(screen.getByText('500')).toBeInTheDocument();   // 이달 사용 크레딧
    expect(screen.getByText('5')).toBeInTheDocument();     // 이달 비디오
  });

  it('should show edit modal when edit button is clicked', async () => {
    render(<UserDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('Test User - 회원 상세')).toBeInTheDocument();
    });

    // 수정 버튼 클릭
    const editButton = screen.getByText('수정');
    fireEvent.click(editButton);

    // 모달이 표시됨을 확인 (모달 제목 확인)
    await waitFor(() => {
      expect(screen.getByText('회원 정보 수정')).toBeInTheDocument();
    });
  });

  it('should update user data in modal', async () => {
    const { updateUser } = require('@/lib/api/users');
    render(<UserDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('Test User - 회원 상세')).toBeInTheDocument();
    });

    // 수정 버튼 클릭
    const editButton = screen.getByText('수정');
    fireEvent.click(editButton);

    // 모달에서 이름 수정
    await waitFor(() => {
      const nameInput = screen.getByDisplayValue('Test User');
      expect(nameInput).toBeInTheDocument();
    });

    // 저장 버튼 클릭
    const saveButton = screen.getAllByText('저장')[0];
    fireEvent.click(saveButton);

    await waitFor(() => {
      expect(updateUser).toHaveBeenCalledWith(
        '1',
        expect.any(Object)
      );
    });
  });

  it('should handle back button navigation', async () => {
    render(<UserDetailPage />);

    await waitFor(() => {
      expect(screen.getByText('Test User - 회원 상세')).toBeInTheDocument();
    });

    // 뒤로가기 버튼 존재 확인
    const backButton = screen.getByText(/목록으로 돌아가기/);
    expect(backButton).toBeInTheDocument();
  });

  it('should display error when user not found', async () => {
    const { getUser } = require('@/lib/api/users');
    getUser.mockRejectedValueOnce(new Error('User not found'));

    render(<UserDetailPage />);

    await waitFor(() => {
      // 에러 메시지가 표시됨을 확인
      expect(screen.getByText(/사용자를 찾을 수 없습니다|예상치 못한 오류/i)).toBeInTheDocument();
    });
  });
});
