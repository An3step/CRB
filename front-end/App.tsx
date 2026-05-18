import { useEffect, useState } from 'react';
import { Header } from './components/Header';
import { FileUpload } from './components/FileUpload';
import { AuthModal } from './components/AuthModal';
import { ProfileModal } from './components/ProfileModal';
import type { AuthResult } from './lib/auth-api';

const AUTH_TOKEN_STORAGE_KEY = 'contentclr-auth-token';

export default function App() {
  const [showAuthModal, setShowAuthModal] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [authMode, setAuthMode] = useState<'login' | 'register'>('login');
  const [isAuthenticated, setIsAuthenticated] = useState(false);
  const [userName, setUserName] = useState('');
  const [authToken, setAuthToken] = useState('');

  useEffect(() => {
    const savedToken = window.localStorage.getItem(AUTH_TOKEN_STORAGE_KEY);
    if (savedToken) {
      setAuthToken(savedToken);
      setIsAuthenticated(true);
    }
  }, []);

  const handleAuthClick = (mode: 'login' | 'register') => {
    setAuthMode(mode);
    setShowAuthModal(true);
  };

  const handleAuthSuccess = (authResult: AuthResult) => {
    setIsAuthenticated(true);
    setUserName(authResult.username);
    setAuthToken(authResult.token);
    window.localStorage.setItem(AUTH_TOKEN_STORAGE_KEY, authResult.token);
    setShowAuthModal(false);
  };

  const handleLogout = () => {
    setIsAuthenticated(false);
    setUserName('');
    setAuthToken('');
    setShowProfileModal(false);
    window.localStorage.removeItem(AUTH_TOKEN_STORAGE_KEY);
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-white">
      <Header
        isAuthenticated={isAuthenticated}
        hasToken={Boolean(authToken)}
        userName={userName}
        onAuthClick={handleAuthClick}
        onProfileClick={() => setShowProfileModal(true)}
        onLogout={handleLogout}
      />

      <main className="container mx-auto px-4 py-12">
        <FileUpload isAuthenticated={isAuthenticated} />
      </main>

      {showAuthModal && (
        <AuthModal
          mode={authMode}
          onClose={() => setShowAuthModal(false)}
          onSuccess={handleAuthSuccess}
          onModeSwitch={() => setAuthMode(authMode === 'login' ? 'register' : 'login')}
        />
      )}

      {showProfileModal && authToken && (
        <ProfileModal
          token={authToken}
          onClose={() => setShowProfileModal(false)}
          onUnauthorized={handleLogout}
        />
      )}
    </div>
  );
}
