import { useState } from 'react';
import type React from 'react';
import { X, Mail, Lock, User } from 'lucide-react';
import { loginUser, registerUser, type AuthResult } from '../lib/auth-api';

interface AuthModalProps {
  mode: 'login' | 'register';
  onClose: () => void;
  onSuccess: (result: AuthResult) => void;
  onModeSwitch: () => void;
}

export function AuthModal({ mode, onClose, onSuccess, onModeSwitch }: AuthModalProps) {
  const [name, setName] = useState('');
  const [email, setEmail] = useState(''); // только для регистрации
  const [password, setPassword] = useState('');
  const [errorMessage, setErrorMessage] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();


    if (
      (mode === 'register' && (!name.trim() || !email || !password)) ||
      (mode === 'login' && (!name.trim() || !password))
    ) {
      setErrorMessage('Заполните все обязательные поля.');
      return;
    }

    setErrorMessage('');
    setIsSubmitting(true);

    try {
      const authResult =
        mode === 'register'
          ? await registerUser({ username: name.trim(), email: email.trim(), password })
          : await loginUser({ username: name.trim(), password });

      onSuccess(authResult);
    } catch (error) {
      setErrorMessage(error instanceof Error ? error.message : 'Не удалось выполнить запрос.');
    } finally {
      setIsSubmitting(false);
    }
  };

  const title = mode === 'login' ? 'Вход в аккаунт' : 'Регистрация';
  const subtitle = mode === 'login' ? 'Войдите, чтобы продолжить' : 'Создайте новый аккаунт';
  const submitLabel = mode === 'login' ? 'Войти' : 'Зарегистрироваться';
  const switchText = mode === 'login' ? 'Нет аккаунта? ' : 'Уже есть аккаунт? ';
  const switchAction = mode === 'login' ? 'Зарегистрируйтесь' : 'Войдите';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="relative w-full max-w-md rounded-2xl bg-white shadow-2xl animate-fadeIn">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-2 text-gray-400 transition-colors hover:bg-gray-100 hover:text-gray-600"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="p-8">
          <div className="mb-8 text-center">
            <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-blue-800">
              <User className="h-8 w-8 text-white" />
            </div>
            <h2 className="mb-2 text-blue-900">{title}</h2>
            <p className="text-gray-600">{subtitle}</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4">
            {errorMessage && (
              <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {errorMessage}
              </div>
            )}

            <div>
              <label className="mb-2 block text-gray-700">Логин*</label>
              <div className="relative">
                <User className="absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-400" />
                <input
                  type="text"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  className="w-full rounded-lg border border-gray-300 py-3 pl-10 pr-4 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Ваш логин"
                />
              </div>
            </div>

            <div>
              <label className="mb-2 block text-gray-700">Пароль*</label>
              <div className="relative">
                <Lock className="absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-400" />
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  className="w-full rounded-lg border border-gray-300 py-3 pl-10 pr-4 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
                  placeholder="Введите пароль"
                />
              </div>
            </div>

            {mode === 'register' && (
              <div>
                <label className="mb-2 block text-gray-700">Email*</label>
                <div className="relative">
                  <Mail className="absolute left-3 top-1/2 h-5 w-5 -translate-y-1/2 text-gray-400" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full rounded-lg border border-gray-300 py-3 pl-10 pr-4 focus:border-transparent focus:outline-none focus:ring-2 focus:ring-blue-500"
                    placeholder="email@example.com"
                  />
                </div>
              </div>
            )}

            <button
              type="submit"
              disabled={isSubmitting}
              className="mt-6 w-full rounded-lg bg-blue-600 py-3 text-white transition-colors hover:bg-blue-700 disabled:cursor-not-allowed disabled:bg-blue-400"
            >
              {isSubmitting ? 'Подождите...' : submitLabel}
            </button>
          </form>

          <div className="mt-6 text-center">
            <p className="text-gray-600">
              {switchText}
              <button onClick={onModeSwitch} className="text-blue-600 hover:text-blue-700">
                {switchAction}
              </button>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
