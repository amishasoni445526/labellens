import { createContext, useContext, useEffect, useState } from 'react';
import { apiClient } from './client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    apiClient
      .get('/auth/me')
      .then((res) => {
        if (active) setUser(res.data);
      })
      .catch(() => {
        if (active) setUser(null);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function login(identifier, password) {
    const res = await apiClient.post('/auth/login', { identifier, password });
    setUser(res.data);
    return res.data;
  }

  async function register(payload) {
    const res = await apiClient.post('/auth/register', payload);
    setUser(res.data);
    return res.data;
  }

  async function updateProfile(updates) {
    const res = await apiClient.patch('/auth/profile', updates);
    setUser(res.data);
    return res.data;
  }

  async function logout() {
    await apiClient.post('/auth/logout');
    setUser(null);
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, updateProfile, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
