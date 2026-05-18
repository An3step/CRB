import { useEffect, useState } from 'react';
import { Mail, User, X, Star, Trash2 } from 'lucide-react';
import { fetchCurrentUser, fetchUserResults, toggleResultFavorite, deleteResult, type UserProfile, type SavedResult } from '../lib/auth-api';

interface ProfileModalProps {
  token: string;
  onClose: () => void;
  onUnauthorized: () => void;
}

export function ProfileModal({ token, onClose, onUnauthorized }: ProfileModalProps) {
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [results, setResults] = useState<SavedResult[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [resultsLoading, setResultsLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [resultsError, setResultsError] = useState('');
  const [activeTab, setActiveTab] = useState<'profile' | 'results'>('profile');
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [favoriteUpdatingId, setFavoriteUpdatingId] = useState<number | null>(null);
  const [showResultModal, setShowResultModal] = useState(false);
  const [selectedResult, setSelectedResult] = useState<SavedResult | null>(null);

  // Load profile on mount
  useEffect(() => {
    let isMounted = true;

    const loadProfile = async () => {
      setIsLoading(true);
      setErrorMessage('');

      try {
        const userProfile = await fetchCurrentUser(token);
        if (isMounted) {
          setProfile(userProfile);
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Не удалось загрузить профиль.';
        if (isMounted) {
          setErrorMessage(message);
        }
        if (message.toLowerCase().includes('token') || message.toLowerCase().includes('authorization')) {
          onUnauthorized();
        }
      } finally {
        if (isMounted) {
          setIsLoading(false);
        }
      }
    };

    loadProfile();

    return () => {
      isMounted = false;
    };
  }, [token, onUnauthorized]);

  // Load results when switching to results tab
  useEffect(() => {
    if (activeTab !== 'results') return;

    let isMounted = true;

    const loadResults = async () => {
      setResultsLoading(true);
      setResultsError('');

      try {
        const userResults = await fetchUserResults(token);
        if (isMounted) {
          setResults(userResults);
        }
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Не удалось загрузить результаты.';
        if (isMounted) {
          setResultsError(message);
        }
      } finally {
        if (isMounted) {
          setResultsLoading(false);
        }
      }
    };

    loadResults();

    return () => {
      isMounted = false;
    };
  }, [activeTab, token]);

  const handleToggleFavorite = async (resultId: number) => {
    setFavoriteUpdatingId(resultId);
    try {
      await toggleResultFavorite(token, resultId);
      setResults(prev =>
        prev.map(r =>
          r.result_id === resultId ? { ...r, is_favorite: !r.is_favorite } : r
        ).sort((a, b) => (b.is_favorite ? 1 : 0) - (a.is_favorite ? 1 : 0))
      );
    } catch (error) {
      console.error('Failed to toggle favorite:', error);
    } finally {
      setFavoriteUpdatingId(null);
    }
  };

  const handleDeleteResult = async (resultId: number) => {
    setDeletingId(resultId);
    try {
      await deleteResult(token, resultId);
      setResults(prev => prev.filter(r => r.result_id !== resultId));
    } catch (error) {
      console.error('Failed to delete result:', error);
    } finally {
      setDeletingId(null);
    }
  };

  const handleViewResult = (result: SavedResult) => {
    setSelectedResult(result);
    setShowResultModal(true);
  };

  const escapeHtml = (text: string) =>
    text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');

  const markdownToHtml = (markdown: string) => {
    let html = escapeHtml(markdown);

    html = html.replace(/```([\s\S]*?)```/g, (_, code) =>
      `<pre class="bg-slate-100 p-4 rounded-lg overflow-x-auto"><code>${code}</code></pre>`
    );
    html = html.replace(/\[(.+?)\]\((https?:\/\/[^\s)]+)\)/g, '<a href="$2" target="_blank" rel="noreferrer" class="text-blue-600 underline">$1</a>');
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/__(.+?)__/g, '<strong>$1</strong>');
    html = html.replace(/`([^`]+?)`/g, '<code class="bg-gray-100 px-1 py-0.5 rounded text-xs">$1</code>');
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
    html = html.replace(/_(.+?)_/g, '<em>$1</em>');
    html = html.replace(/^(#{1,6})\s+(.+)$/gm, (_, hashes, content) => {
      const level = Math.min(hashes.length, 6);
      return `<h${level} class="mt-4 mb-2 text-gray-900">${content}</h${level}>`;
    });

    const lines = html.split(/\r?\n/);
    const blocks: string[] = [];
    let inList = false;

    lines.forEach((line) => {
      if (/^\s*$/.test(line)) {
        if (inList) {
          blocks.push('</ul>');
          inList = false;
        }
        return;
      }

      const listMatch = line.match(/^\s*[-*+]\s+(.+)$/);
      if (listMatch) {
        if (!inList) {
          blocks.push('<ul class="list-disc pl-6 mb-4">');
          inList = true;
        }
        blocks.push(`<li>${listMatch[1]}</li>`);
        return;
      }

      if (inList) {
        blocks.push('</ul>');
        inList = false;
      }

      if (/^<h[1-6]/.test(line) || /^<pre/.test(line)) {
        blocks.push(line);
        return;
      }

      blocks.push(`<p class="mb-4">${line}</p>`);
    });

    if (inList) {
      blocks.push('</ul>');
    }

    return `<div class="prose prose-sm max-w-none text-gray-900">${blocks.join('')}</div>`;
  };

  const truncateText = (text: string, maxLength: number = 150) => {
    if (text.length <= maxLength) return text;
    return text.substring(0, maxLength) + '...';
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4">
      <div className="relative w-full max-w-2xl max-h-[90vh] rounded-2xl bg-white shadow-2xl overflow-hidden flex flex-col">
        <button
          onClick={onClose}
          className="absolute right-4 top-4 rounded-lg p-2 text-gray-400 transition-colors hover:bg-gray-100 hover:text-gray-600 z-10"
        >
          <X className="h-5 w-5" />
        </button>

        <div className="flex-shrink-0 border-b border-gray-200">
          <div className="flex">
            <button
              onClick={() => setActiveTab('profile')}
              className={`flex-1 px-4 py-3 text-center font-medium transition-colors ${
                activeTab === 'profile'
                  ? 'text-blue-600 border-b-2 border-blue-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Профиль
            </button>
            <button
              onClick={() => setActiveTab('results')}
              className={`flex-1 px-4 py-3 text-center font-medium transition-colors ${
                activeTab === 'results'
                  ? 'text-blue-600 border-b-2 border-blue-600'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              Мои результаты
            </button>
          </div>
        </div>

        <div className="flex-1 overflow-y-auto">
          {activeTab === 'profile' ? (
            <div className="p-8">
              <div className="mb-8 text-center">
                <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-blue-800">
                  <User className="h-8 w-8 text-white" />
                </div>
                <h2 className="mb-2 text-2xl font-bold text-blue-900">Личный кабинет</h2>
                <p className="text-gray-600">Ваши данные и результаты обработки</p>
              </div>

              {isLoading && (
                <div className="rounded-lg border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-blue-700">
                  Загружаем профиль...
                </div>
              )}

              {!isLoading && errorMessage && (
                <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                  {errorMessage}
                </div>
              )}

              {!isLoading && profile && (
                <div className="space-y-4">
                  <div className="flex items-center gap-3 rounded-xl border border-gray-200 bg-gray-50 px-4 py-4">
                    <User className="h-5 w-5 text-blue-600" />
                    <div>
                      <div className="text-sm text-gray-500">Имя пользователя</div>
                      <div className="text-gray-900">{profile.username}</div>
                    </div>
                  </div>

                  <div className="flex items-center gap-3 rounded-xl border border-gray-200 bg-gray-50 px-4 py-4">
                    <Mail className="h-5 w-5 text-blue-600" />
                    <div>
                      <div className="text-sm text-gray-500">Электронная почта</div>
                      <div className="text-gray-900">{profile.email}</div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="p-8">
              <h2 className="mb-6 text-2xl font-bold text-blue-900">Мои результаты</h2>

              {resultsLoading && (
                <div className="rounded-lg border border-blue-100 bg-blue-50 px-4 py-3 text-sm text-blue-700">
                  Загружаем результаты...
                </div>
              )}

              {!resultsLoading && resultsError && (
                <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                  {resultsError}
                </div>
              )}

              {!resultsLoading && results.length === 0 && !resultsError && (
                <div className="rounded-lg border border-gray-200 bg-gray-50 px-4 py-6 text-center text-gray-600">
                  У вас пока нет результатов. Загрузите файл и обработайте его.
                </div>
              )}

              {!resultsLoading && results.length > 0 && (
                <div className="space-y-3">
                  {results.map(result => (
                    <div
                      key={result.result_id}
                      className="flex items-start gap-4 rounded-lg border border-gray-200 bg-white p-4 hover:shadow-md transition-shadow"
                    >
                      <div className="flex-1 min-w-0 cursor-pointer" onClick={() => handleViewResult(result)}>
                        <div className="font-medium text-gray-900 truncate">{result.file_name}</div>
                        <div className="text-sm text-gray-600 mt-1 line-clamp-2">{truncateText(result.result)}</div>
                        <div className="text-xs text-gray-400 mt-2">
                          {new Date(result.created_at).toLocaleDateString('ru-RU')}
                        </div>
                      </div>

                      <div className="flex gap-2 flex-shrink-0">
                        <button
                          onClick={() => handleToggleFavorite(result.result_id)}
                          disabled={favoriteUpdatingId === result.result_id}
                          className="p-2 rounded-lg transition-colors hover:bg-yellow-50 disabled:opacity-50"
                          title={result.is_favorite ? 'Удалить из избранного' : 'Добавить в избранное'}
                        >
                          <Star
                            className={`h-5 w-5 ${
                              result.is_favorite
                                ? 'fill-yellow-400 text-yellow-400'
                                : 'text-gray-400 hover:text-yellow-400'
                            }`}
                          />
                        </button>
                        <button
                          onClick={() => handleDeleteResult(result.result_id)}
                          disabled={deletingId === result.result_id}
                          className="p-2 rounded-lg transition-colors hover:bg-red-50 disabled:opacity-50"
                          title="Удалить результат"
                        >
                          <Trash2 className="h-5 w-5 text-gray-400 hover:text-red-500" />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {showResultModal && selectedResult && (
        <div className="fixed inset-0 bg-black bg-opacity-60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl shadow-2xl w-full max-w-3xl max-h-[90vh] overflow-y-auto relative">
            <button
              onClick={() => setShowResultModal(false)}
              className="absolute top-6 right-6 p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors z-10"
            >
              <X className="w-6 h-6" />
            </button>

            <div className="p-8">
              <div className="mb-6">
                <h2 className="text-blue-900 text-2xl font-semibold mb-2">Результат обработки</h2>
                <p className="text-gray-600 text-sm">
                  Файл: <span className="font-medium">{selectedResult.file_name}</span>
                </p>
                <p className="text-gray-600 text-sm">
                  Дата обработки: {new Date(selectedResult.created_at).toLocaleString('ru-RU')}
                </p>
              </div>

              <div className="space-y-4 text-sm">
                <div
                  className="prose prose-sm max-w-none text-gray-900"
                  dangerouslySetInnerHTML={{ __html: markdownToHtml(selectedResult.result) }}
                />
                <button
                  type="button"
                  onClick={() => setShowResultModal(false)}
                  className="mt-4 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                >
                  Закрыть
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
