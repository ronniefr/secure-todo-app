// src/contexts/AuthContext.js
import React, { createContext, useContext, useState, useEffect } from 'react';
import api from '../utils/api';

const AuthContext = createContext();

export function useAuth() {
  return useContext(AuthContext);
}

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    // Check if we have a token in memory (for page refreshes)
    const token = sessionStorage.getItem('token');
    if (token) {
      api.setAuthToken(token);
      setCurrentUser({ token });
    }
    setLoading(false);
  }, []);

  async function login(username, password) {
    try {
      setError('');
      const response = await api.post('/login', { username, password });
      const { access_token } = response.data;
      
      api.setAuthToken(access_token);
      sessionStorage.setItem('token', access_token);
      setCurrentUser({ token: access_token });
      
      return response.data;
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to login');
      throw err;
    }
  }

  async function register(username, password) {
    try {
      setError('');
      const response = await api.post('/register', { username, password });
      return response.data;
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to register');
      throw err;
    }
  }

  function logout() {
    setCurrentUser(null);
    api.setAuthToken(null);
    sessionStorage.removeItem('token');
  }

  const value = {
    currentUser,
    login,
    register,
    logout,
    error,
    setError
  };

  return (
    <AuthContext.Provider value={value}>
      {!loading && children}
    </AuthContext.Provider>
  );
}