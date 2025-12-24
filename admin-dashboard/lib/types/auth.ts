// lib/types/auth.ts
export interface LoginRequest {
  email: string;
  password: string;
}

export interface LoginResponse {
  accessToken: string;
  refreshToken: string;
  admin: {
    id: string;
    name: string;
    email: string;
    role: 'admin';
  };
}

export interface AuthState {
  admin: LoginResponse['admin'] | null;
  accessToken: string | null;
  isAuthenticated: boolean;
}
