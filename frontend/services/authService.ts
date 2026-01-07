/**
 * Authentication API Service
 * Handles all communication with the backend auth endpoints
 */

// Use relative URL in production (same origin), absolute URL in development
const isProduction = import.meta.env.PROD;
const API_BASE_URL = isProduction ? '/api' : 'http://localhost:5001/api';

// Token storage keys
const ACCESS_TOKEN_KEY = 'access_token';
const REFRESH_TOKEN_KEY = 'refresh_token';
const USER_KEY = 'user';

// Types
export interface AuthUser {
    id: number;
    email: string;
    name: string;
    provider_id: string | null;
    role: 'provider' | 'administrator';
    is_active: boolean;
    created_at: string;
}

export interface LoginResponse {
    success: boolean;
    message?: string;
    error?: string;
    access_token?: string;
    refresh_token?: string;
    user?: AuthUser;
}

export interface SignupResponse {
    success: boolean;
    message?: string;
    error?: string;
    user?: AuthUser;
}

export interface ChatHistoryMessage {
    id: number;
    user_id: number;
    message_content: string;
    role: 'user' | 'assistant';
    session_id: string | null;
    timestamp: string;
    extra_data?: Record<string, any>;
}

export interface ChatHistoryResponse {
    success: boolean;
    messages: ChatHistoryMessage[];
    pagination?: {
        total: number;
        limit: number;
        offset: number;
        has_more: boolean;
    };
}

export interface ChatMessageResponse {
    success: boolean;
    user_message?: ChatHistoryMessage;
    ai_response?: ChatHistoryMessage;
    error?: string;
}

// Token Management
export const getAccessToken = (): string | null => {
    return localStorage.getItem(ACCESS_TOKEN_KEY);
};

export const getRefreshToken = (): string | null => {
    return localStorage.getItem(REFRESH_TOKEN_KEY);
};

export const setTokens = (accessToken: string, refreshToken: string): void => {
    localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
    localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
};

export const clearTokens = (): void => {
    localStorage.removeItem(ACCESS_TOKEN_KEY);
    localStorage.removeItem(REFRESH_TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
};

export const getStoredUser = (): AuthUser | null => {
    const userStr = localStorage.getItem(USER_KEY);
    if (userStr) {
        try {
            return JSON.parse(userStr);
        } catch {
            return null;
        }
    }
    return null;
};

export const setStoredUser = (user: AuthUser): void => {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
};

// Check if token is expired (basic check based on JWT structure)
export const isTokenExpired = (token: string): boolean => {
    try {
        const payload = JSON.parse(atob(token.split('.')[1]));
        const expiry = payload.exp * 1000; // Convert to milliseconds
        return Date.now() >= expiry;
    } catch {
        return true;
    }
};

// Get authorization header
export const getAuthHeader = (): { Authorization: string } | {} => {
    const token = getAccessToken();
    if (token && !isTokenExpired(token)) {
        return { Authorization: `Bearer ${token}` };
    }
    return {};
};

// API Functions

/**
 * Login with email and password
 */
export const loginWithEmail = async (email: string, password: string): Promise<LoginResponse> => {
    const response = await fetch(`${API_BASE_URL}/auth/login`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
    });

    const data: LoginResponse = await response.json();

    if (data.success && data.access_token && data.refresh_token && data.user) {
        setTokens(data.access_token, data.refresh_token);
        setStoredUser(data.user);
    }

    return data;
};

/**
 * Sign up with email and password
 */
export const signUp = async (
    name: string,
    email: string,
    password: string,
    providerId: string
): Promise<SignupResponse> => {
    const response = await fetch(`${API_BASE_URL}/auth/signup`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({
            name,
            email,
            password,
            provider_id: providerId,
        }),
    });

    return response.json();
};

/**
 * Login with Google credential
 */
export const loginWithGoogle = async (credential: string): Promise<LoginResponse> => {
    const response = await fetch(`${API_BASE_URL}/auth/login/google`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
        },
        body: JSON.stringify({ credential }),
    });

    const data: LoginResponse = await response.json();

    if (data.success && data.access_token && data.refresh_token && data.user) {
        setTokens(data.access_token, data.refresh_token);
        setStoredUser(data.user);
    }

    return data;
};

/**
 * Refresh access token
 */
export const refreshAccessToken = async (): Promise<string | null> => {
    const refreshToken = getRefreshToken();
    if (!refreshToken) return null;

    try {
        const response = await fetch(`${API_BASE_URL}/auth/refresh`, {
            method: 'POST',
            headers: {
                Authorization: `Bearer ${refreshToken}`,
            },
        });

        const data = await response.json();

        if (data.success && data.access_token) {
            localStorage.setItem(ACCESS_TOKEN_KEY, data.access_token);
            return data.access_token;
        }
    } catch (error) {
        console.error('Token refresh failed:', error);
    }

    return null;
};

/**
 * Logout - invalidate session on server
 */
export const logout = async (): Promise<void> => {
    const token = getAccessToken();

    if (token) {
        try {
            await fetch(`${API_BASE_URL}/auth/logout`, {
                method: 'POST',
                headers: {
                    Authorization: `Bearer ${token}`,
                },
            });
        } catch (error) {
            console.error('Logout request failed:', error);
        }
    }

    clearTokens();
};

/**
 * Get current user profile
 */
export const getCurrentUser = async (): Promise<AuthUser | null> => {
    const token = getAccessToken();
    if (!token) return null;

    try {
        const response = await fetch(`${API_BASE_URL}/auth/me`, {
            headers: {
                Authorization: `Bearer ${token}`,
            },
        });

        const data = await response.json();

        if (data.success && data.user) {
            setStoredUser(data.user);
            return data.user;
        }
    } catch (error) {
        console.error('Failed to get current user:', error);
    }

    return null;
};

/**
 * Fetch chat history for current user
 */
export const fetchChatHistory = async (
    limit: number = 50,
    offset: number = 0,
    order: 'asc' | 'desc' = 'desc'
): Promise<ChatHistoryResponse> => {
    const token = getAccessToken();
    if (!token) {
        throw new Error('Not authenticated');
    }

    const params = new URLSearchParams({
        limit: limit.toString(),
        offset: offset.toString(),
        order,
    });

    const response = await fetch(`${API_BASE_URL}/chat/history?${params}`, {
        headers: {
            Authorization: `Bearer ${token}`,
        },
    });

    if (!response.ok) {
        if (response.status === 401) {
            throw new Error('Authentication expired');
        }
        throw new Error('Failed to fetch chat history');
    }

    return response.json();
};

/**
 * Send a chat message
 */
export const sendChatMessage = async (
    message: string,
    sessionId?: string
): Promise<ChatMessageResponse> => {
    const token = getAccessToken();
    if (!token) {
        throw new Error('Not authenticated');
    }

    const response = await fetch(`${API_BASE_URL}/chat/message`, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
            message,
            session_id: sessionId,
        }),
    });

    if (!response.ok) {
        if (response.status === 401) {
            throw new Error('Authentication expired');
        }
        throw new Error('Failed to send message');
    }

    return response.json();
};

/**
 * Check if user is authenticated (has valid token)
 */
export const isAuthenticated = (): boolean => {
    const token = getAccessToken();
    return token !== null && !isTokenExpired(token);
};
