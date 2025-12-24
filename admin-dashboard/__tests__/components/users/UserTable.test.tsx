// __tests__/components/users/UserTable.test.tsx
import { render, screen } from '@testing-library/react';
import { UserTable } from '@/components/users/UserTable';
import type { User } from '@/lib/types/user';

const mockUsers: User[] = [
  {
    id: '1',
    name: 'Test User 1',
    email: 'test1@example.com',
    emailVerified: true,
    role: 'user',
    status: 'active',
    createdAt: '2025-01-01T00:00:00Z',
  },
  {
    id: '2',
    name: 'Test User 2',
    email: 'test2@example.com',
    emailVerified: true,
    role: 'user',
    status: 'inactive',
    createdAt: '2025-01-02T00:00:00Z',
  },
];

describe('UserTable', () => {
  it('should render user table with data', () => {
    render(
      <UserTable
        users={mockUsers}
        onRowClick={jest.fn()}
        isLoading={false}
      />
    );

    expect(screen.getByText('Test User 1')).toBeInTheDocument();
    expect(screen.getByText('test1@example.com')).toBeInTheDocument();
    expect(screen.getByText('활성')).toBeInTheDocument();
  });

  it('should show loading state', () => {
    render(
      <UserTable users={[]} onRowClick={jest.fn()} isLoading={true} />
    );

    expect(screen.getByText('로딩 중...')).toBeInTheDocument();
  });

  it('should show empty state', () => {
    render(
      <UserTable users={[]} onRowClick={jest.fn()} isLoading={false} />
    );

    expect(screen.getByText('사용자가 없습니다')).toBeInTheDocument();
  });
});
