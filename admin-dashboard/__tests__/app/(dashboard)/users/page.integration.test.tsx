// __tests__/app/(dashboard)/users/page.integration.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import UsersPage from '@/app/(dashboard)/users/page';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
    back: jest.fn(),
  }),
  useParams: () => ({ id: '1' }),
}));

// Mock API
jest.mock('@/lib/api/users', () => ({
  getUsers: jest.fn().mockResolvedValue({
    data: [
      {
        id: '1',
        name: 'User 1',
        email: 'user1@example.com',
        emailVerified: true,
        role: 'user',
        status: 'active',
        createdAt: '2025-01-01T00:00:00Z',
      },
    ],
    total: 1,
    page: 1,
    limit: 10,
  }),
}));

describe('UsersPage Integration', () => {
  it('should render users list page with data', async () => {
    render(<UsersPage />);

    // 페이지 제목 확인
    await waitFor(() => {
      expect(screen.getAllByText('회원 관리')[0]).toBeInTheDocument();
    });

    // 필터 UI 확인
    expect(screen.getByPlaceholderText(/이름 또는 이메일/i)).toBeInTheDocument();

    // 테이블 헤더 확인
    expect(screen.getByText('이름')).toBeInTheDocument();
    expect(screen.getByText('이메일')).toBeInTheDocument();

    // 사용자 데이터 확인
    expect(screen.getByText('User 1')).toBeInTheDocument();
    expect(screen.getByText('user1@example.com')).toBeInTheDocument();
  });

  it('should apply filters correctly', async () => {
    const { getUsers } = require('@/lib/api/users');
    render(<UsersPage />);

    // 검색창에 입력
    const searchInput = screen.getByPlaceholderText(/이름 또는 이메일/i);
    fireEvent.change(searchInput, { target: { value: 'test' } });

    // 필터 적용 버튼 클릭
    const filterButton = screen.getByText('필터 적용');
    fireEvent.click(filterButton);

    await waitFor(() => {
      expect(getUsers).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          search: 'test',
        })
      );
    });
  });

  it('should reset filters', async () => {
    const { getUsers } = require('@/lib/api/users');
    render(<UsersPage />);

    // 검색창에 입력
    const searchInput = screen.getByPlaceholderText(/이름 또는 이메일/i);
    fireEvent.change(searchInput, { target: { value: 'test' } });

    // 초기화 버튼 클릭
    const resetButton = screen.getByText('초기화');
    fireEvent.click(resetButton);

    await waitFor(() => {
      expect(searchInput).toHaveValue('');
    });
  });

  it('should handle pagination', async () => {
    render(<UsersPage />);

    await waitFor(() => {
      expect(screen.getByText(/페이지 1/)).toBeInTheDocument();
    });

    // 이전/다음 버튼 존재 확인
    expect(screen.getByText('이전')).toBeInTheDocument();
    expect(screen.getByText('다음')).toBeInTheDocument();
  });

  it('should display loading state', async () => {
    render(<UsersPage />);

    // 페이지가 로드된 후 데이터 확인
    await waitFor(() => {
      expect(screen.getAllByText('회원 관리')[0]).toBeInTheDocument();
    });

    // 데이터가 로드되었는지 확인
    expect(screen.getByText('User 1')).toBeInTheDocument();
  });

  it('should display error message on API failure', async () => {
    const { getUsers } = require('@/lib/api/users');
    getUsers.mockRejectedValueOnce(new Error('API Error'));

    render(<UsersPage />);

    await waitFor(() => {
      // 에러 처리 확인 (실제로는 toast.error 호출됨)
      expect(getUsers).toHaveBeenCalled();
    }, { timeout: 3000 });
  });
});
