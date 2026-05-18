export interface AuthPayload {
  username?: string;
  email?: string;
  password: string;
}

export interface AuthResult {
  token: string;
  token_type: string;
  username: string;
  email: string;
}

export interface UserProfile {
  username: string;
  email: string;
}

export interface SavedResult {
  id: number;
  result_id: number;
  saved_name: string | null;
  is_favorite: boolean;
  file_name: string;
  result: string;
  created_at: string;
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000';

function extractErrorMessage(data: unknown, fallbackMessage: string): string {
  if (typeof data === 'string') {
    return data;
  }

  if (data && typeof data === 'object' && 'detail' in data) {
    const detail = (data as { detail?: unknown }).detail;

    if (typeof detail === 'string') {
      return detail;
    }

    if (Array.isArray(detail)) {
      return detail
        .map((item) => {
          if (typeof item === 'string') {
            return item;
          }

          if (item && typeof item === 'object' && 'msg' in item) {
            return String((item as { msg?: unknown }).msg ?? '');
          }

          return '';
        })
        .filter(Boolean)
        .join(', ');
    }
  }

  return fallbackMessage;
}

async function requestAuth(endpoint: '/auth/register' | '/auth/login', payload: AuthPayload): Promise<AuthResult> {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(extractErrorMessage(data, 'Authentication request failed'));
  }

  return data as AuthResult;
}

export function registerUser(payload: Required<Pick<AuthPayload, 'username'>> & Pick<AuthPayload, 'email' | 'password'>) {
  return requestAuth('/auth/register', payload);
}

export function loginUser(payload: Pick<AuthPayload, 'username' | 'password'>) {
  return requestAuth('/auth/login', payload);
}

export async function fetchCurrentUser(token: string): Promise<UserProfile> {
  const response = await fetch(`${API_BASE_URL}/auth/me`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(extractErrorMessage(data, 'Failed to load user profile'));
  }

  return data as UserProfile;
}

export async function fetchUserResults(token: string): Promise<SavedResult[]> {
  const response = await fetch(`${API_BASE_URL}/results`, {
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(extractErrorMessage(data, 'Failed to load results'));
  }

  return data as SavedResult[];
}

export async function toggleResultFavorite(token: string, resultId: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/results/${resultId}/favorite`, {
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    throw new Error(extractErrorMessage(data, 'Failed to toggle favorite'));
  }
}

export async function deleteResult(token: string, resultId: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/results/${resultId}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${token}`,
    },
  });

  if (!response.ok) {
    const data = await response.json().catch(() => null);
    throw new Error(extractErrorMessage(data, 'Failed to delete result'));
  }
}
