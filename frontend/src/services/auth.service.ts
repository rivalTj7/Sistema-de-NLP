import api from './api';
import Cookies from 'js-cookie';
import { User, LoginCredentials, AuthResponse } from '@/types';

class AuthService {
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    const response = await api.post<AuthResponse>('/auth/login', credentials);
    Cookies.set('token', response.data.access_token, { expires: 7 });
    Cookies.set('user', JSON.stringify(response.data.user), { expires: 7 });
    return response.data;
  }

  async getCurrentUser(): Promise<User> {
    const response = await api.get<{ user: User }>('/auth/me');
    return response.data.user;
  }

  logout(): void {
    Cookies.remove('token');
    Cookies.remove('user');
  }

  getToken(): string | undefined {
    return Cookies.get('token');
  }

  getUser(): User | null {
    const userStr = Cookies.get('user');
    return userStr ? JSON.parse(userStr) : null;
  }

  isAuthenticated(): boolean {
    return !!this.getToken();
  }
}

export default new AuthService();
