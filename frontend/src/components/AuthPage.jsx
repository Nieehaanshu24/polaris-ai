import React, { useState, useEffect } from 'react';
import toast from 'react-hot-toast';
import axios from 'axios';
import '../auth.css';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const GOOGLE_CLIENT_ID = import.meta.env.VITE_GOOGLE_CLIENT_ID || '';

export default function AuthPage({ onLogin }) {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [fullName, setFullName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const validateForm = () => {
    if (!email) {
      setError('Email is required');
      return false;
    }
    if (!/\S+@\S+\.\S+/.test(email)) {
      setError('Please enter a valid email address');
      return false;
    }
    if (!password) {
      setError('Password is required');
      return false;
    }
    if (password.length < 6) {
      setError('Password must be at least 6 characters long');
      return false;
    }
    if (!isLogin && !fullName) {
      setError('Full name is required');
      return false;
    }
    setError('');
    return true;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validateForm()) return;

    setLoading(true);
    try {
      const endpoint = isLogin ? '/api/auth/login' : '/api/auth/register';
      const payload = isLogin
        ? { email, password }
        : { email, password, full_name: fullName };

      const res = await axios.post(`${API_BASE}${endpoint}`, payload);
      const { access_token, user } = res.data;

      toast.success(isLogin ? 'Logged in successfully!' : 'Account registered successfully!');
      onLogin(access_token, user);
    } catch (err) {
      const msg = err.response?.data?.detail || 'Authentication failed. Please try again.';
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleGoogleLoginWithToken = async (credentialToken) => {
    setLoading(true);
    try {
      const res = await axios.post(`${API_BASE}/api/auth/google`, { token: credentialToken });
      const { access_token, user } = res.data;

      toast.success('Signed in with Google!');
      onLogin(access_token, user);
    } catch (err) {
      const msg = err.response?.data?.detail || 'Google Sign-In failed.';
      setError(msg);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!GOOGLE_CLIENT_ID) return;

    const script = document.createElement('script');
    script.src = 'https://accounts.google.com/gsi/client';
    script.async = true;
    script.defer = true;
    document.body.appendChild(script);

    script.onload = () => {
      if (window.google) {
        try {
          window.google.accounts.id.initialize({
            client_id: GOOGLE_CLIENT_ID,
            callback: (response) => {
              if (response.credential) {
                handleGoogleLoginWithToken(response.credential);
              }
            }
          });
          const btn = document.getElementById('google-signin-btn');
          if (btn) {
            window.google.accounts.id.renderButton(btn, {
              theme: 'outline',
              size: 'large',
              width: 340
            });
          }
        } catch (e) {
          console.error('Failed to initialize Google Sign-In:', e);
        }
      }
    };

    return () => {
      if (document.body.contains(script)) {
        document.body.removeChild(script);
      }
    };
  }, []);

  return (
    <div className="auth-container">
      <div className="auth-card">
        <div className="auth-header">
          <div className="auth-logo">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M12 2L15.09 8.26L22 9.27L17 14.14L18.18 21.02L12 17.77L5.82 21.02L7 14.14L2 9.27L8.91 8.26L12 2Z" fill="var(--blue-dark)" stroke="var(--blue)" strokeWidth="2" strokeLinejoin="round"/>
            </svg>
            <span>POLARIS</span>
          </div>
          <h2>{isLogin ? 'Welcome back' : 'Create your account'}</h2>
          <p>{isLogin ? 'Enter your details to access the dashboard' : 'Create an account to start evaluating candidates in Polaris'}</p>
        </div>

        {error && <div className="auth-error-banner">{error}</div>}

        <form onSubmit={handleSubmit} className="auth-form">
          {!isLogin && (
            <div className="form-group">
              <label htmlFor="fullName">Full Name</label>
              <input
                id="fullName"
                type="text"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Sarah Jenkins"
                required
              />
            </div>
          )}

          <div className="form-group">
            <label htmlFor="email">Work Email</label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="sarah@polaris.ai"
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="password">Password</label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
            />
          </div>

          {isLogin && (
            <div className="auth-forgot-password">
              <a href="#" onClick={(e) => { e.preventDefault(); toast('Password reset link has been sent to your email.'); }}>
                Forgot password?
              </a>
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-auth-submit">
            {loading ? 'Processing...' : isLogin ? 'Sign In' : 'Get Started'}
          </button>
        </form>

        <div className="auth-divider">
          <span>or continue with</span>
        </div>

        <div style={{ display: 'flex', justifyContent: 'center', margin: '0.5rem 0' }}>
          {GOOGLE_CLIENT_ID ? (
            <div id="google-signin-btn"></div>
          ) : (
            <div className="auth-google-disabled">
              Google Sign-In is unavailable until <code>VITE_GOOGLE_CLIENT_ID</code> is configured.
            </div>
          )}
        </div>

        <div className="auth-footer">
          <span>{isLogin ? "Don't have an account?" : "Already have an account?"}</span>
          <button onClick={() => { setIsLogin(!isLogin); setError(''); }} className="btn-auth-toggle">
            {isLogin ? 'Sign Up' : 'Log In'}
          </button>
        </div>
      </div>
    </div>
  );
}
