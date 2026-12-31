import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { apiFetch, getAccessToken, getRefreshToken, setTokens } from './api';

export interface UserProfile {
  id: number;
  username: string;
  email: string;
  full_name: string;
  role: 'ADMIN' | 'RECEPTIONIST' | 'TRAINER' | string;
  role_name: string;
  permissions: string[];
  is_active: boolean;
  last_login_at: string | null;
}

interface AuthContextValue {
  user: UserProfile | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<UserProfile>;
  logout: () => Promise<void>;
  hasPermission: (perm: string) => boolean;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getAccessToken() && !getRefreshToken()) {
      setLoading(false);
      return;
    }
    apiFetch<UserProfile>('/api/v1/auth/me')
      .then((profile) => setUser(profile))
      .catch(() => {
        setTokens(null, null);
        setUser(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (username: string, password: string) => {
    const res = await apiFetch<{
      access_token: string;
      refresh_token: string;
      user: UserProfile;
    }>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    });
    setTokens(res.access_token, res.refresh_token);
    setUser(res.user);
    return res.user;
  };

  const logout = async () => {
    const refresh_token = getRefreshToken();
    try {
      await apiFetch('/api/v1/auth/logout', {
        method: 'POST',
        body: JSON.stringify({ refresh_token }),
      });
    } catch {
      // limpiar sesión local aunque el backend no responda
    }
    setTokens(null, null);
    setUser(null);
  };

  const hasPermission = (perm: string) => Boolean(user?.permissions?.includes(perm));

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, hasPermission }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth debe usarse dentro de AuthProvider');
  return ctx;
}
