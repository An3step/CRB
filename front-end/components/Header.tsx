import { CircleUserRound, LogIn, UserPlus, LogOut, User } from 'lucide-react';

interface HeaderProps {
  isAuthenticated: boolean;
  hasToken: boolean;
  userName: string;
  onAuthClick: (mode: 'login' | 'register') => void;
  onProfileClick: () => void;
  onLogout: () => void;
}

export function Header({ isAuthenticated, hasToken, userName, onAuthClick, onProfileClick, onLogout }: HeaderProps) {
  return (
    <header className="bg-white shadow-sm border-b border-gray-200">
      <div className="container mx-auto px-4 py-4 flex justify-between items-center">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 bg-gradient-to-br from-blue-600 to-blue-800 rounded-lg flex items-center justify-center">
            <span className="text-white">📄</span>
          </div>
          <h1 className="text-blue-900">ContentCLR</h1>
        </div>

        <div className="flex items-center gap-3">
          {isAuthenticated ? (
            <>
              {hasToken && (
                <button
                  onClick={onProfileClick}
                  className="flex items-center gap-2 rounded-lg px-4 py-2 text-blue-600 transition-colors hover:bg-blue-50"
                >
                  <CircleUserRound className="w-4 h-4" />
                  <span>Личный кабинет</span>
                </button>
              )}
              <div className="flex items-center gap-2 px-4 py-2 bg-blue-50 rounded-lg">
                <User className="w-4 h-4 text-blue-600" />
                <span className="text-blue-900">{userName}</span>
              </div>
              <button
                onClick={onLogout}
                className="flex items-center gap-2 px-4 py-2 text-gray-700 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              >
                <LogOut className="w-4 h-4" />
                <span>Выйти</span>
              </button>
            </>
          ) : (
            <>
              <button
                onClick={() => onAuthClick('login')}
                className="flex items-center gap-2 px-4 py-2 text-blue-600 hover:bg-blue-50 rounded-lg transition-colors"
              >
                <LogIn className="w-4 h-4" />
                <span>Войти</span>
              </button>
              <button
                onClick={() => onAuthClick('register')}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white hover:bg-blue-700 rounded-lg transition-colors"
              >
                <UserPlus className="w-4 h-4" />
                <span>Регистрация</span>
              </button>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
