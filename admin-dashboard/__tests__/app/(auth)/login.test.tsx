// __tests__/app/(auth)/login.test.tsx
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import LoginPage from '@/app/(auth)/login/page';

// Mock next/navigation
jest.mock('next/navigation', () => ({
  useRouter: () => ({
    push: jest.fn(),
  }),
}));

// Mock authStore
jest.mock('@/lib/store/authStore', () => ({
  useAuthStore: () => ({
    login: jest.fn(),
  }),
}));

// Mock sonner
jest.mock('sonner', () => ({
  toast: {
    success: jest.fn(),
    error: jest.fn(),
  },
}));

describe('LoginPage', () => {
  it('should render login form', () => {
    render(<LoginPage />);
    expect(screen.getByText('VEO Admin 로그인')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('admin@example.com')).toBeInTheDocument();
    expect(screen.getByPlaceholderText('••••••')).toBeInTheDocument();
  });

  it('should show validation error for invalid email', async () => {
    render(<LoginPage />);

    fireEvent.click(screen.getByText('로그인'));

    await waitFor(() => {
      expect(screen.getByText('유효한 이메일을 입력하세요')).toBeInTheDocument();
    });
  });
});
