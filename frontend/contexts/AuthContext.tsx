import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { UserProfile } from '../types';
import * as authService from '../services/authService';

interface AuthContextType {
    user: UserProfile | null;
    isAuthenticated: boolean;
    isAuthLoading: boolean;
    login: (credential: string) => Promise<void>;
    loginWithEmail: (email: string, password: string) => Promise<void>;
    signUp: (name: string, email: string, password: string, providerId: string) => Promise<void>;
    resetPassword: (email: string) => Promise<void>;
    logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const useAuth = () => {
    const context = useContext(AuthContext);
    if (!context) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};

interface AuthProviderProps {
    children: ReactNode;
}

// Convert backend user to frontend UserProfile
const toUserProfile = (backendUser: authService.AuthUser): UserProfile => ({
    id: backendUser.provider_id || String(backendUser.id),
    name: backendUser.name,
    email: backendUser.email,
    role: backendUser.role as 'provider' | 'administrator',
    picture: undefined,
});

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<UserProfile | null>(null);
    const [isAuthLoading, setIsAuthLoading] = useState(true);

    useEffect(() => {
        // Check for existing valid session on mount
        const initializeAuth = async () => {
            try {
                // First check if we have a valid token
                if (authService.isAuthenticated()) {
                    // Try to get stored user
                    const storedUser = authService.getStoredUser();
                    if (storedUser) {
                        setUser(toUserProfile(storedUser));
                    } else {
                        // Fetch from server if not stored
                        const currentUser = await authService.getCurrentUser();
                        if (currentUser) {
                            setUser(toUserProfile(currentUser));
                        }
                    }
                } else {
                    // Check if we can refresh the token
                    const newToken = await authService.refreshAccessToken();
                    if (newToken) {
                        const currentUser = await authService.getCurrentUser();
                        if (currentUser) {
                            setUser(toUserProfile(currentUser));
                        }
                    }
                }
            } catch (error) {
                console.error('Auth initialization failed:', error);
                authService.clearTokens();
            } finally {
                setIsAuthLoading(false);
            }
        };

        initializeAuth();
    }, []);

    const login = async (credential: string) => {
        try {
            // Google login - send credential to backend
            const response = await authService.loginWithGoogle(credential);

            if (!response.success) {
                throw new Error(response.error || 'Google login failed');
            }

            if (response.user) {
                setUser(toUserProfile(response.user));
            }
        } catch (error) {
            console.error('Login failed:', error);
            throw error;
        }
    };

    const loginWithEmail = async (email: string, password: string) => {
        try {
            const response = await authService.loginWithEmail(email, password);

            if (!response.success) {
                throw new Error(response.error || 'Invalid email or password');
            }

            if (response.user) {
                setUser(toUserProfile(response.user));
            }
        } catch (error) {
            console.error('Login failed:', error);
            throw error;
        }
    };

    const signUp = async (name: string, email: string, password: string, providerId: string) => {
        try {
            const response = await authService.signUp(name, email, password, providerId);

            if (!response.success) {
                throw new Error(response.error || 'Registration failed');
            }

            // Don't auto-login after signup - let user sign in
            return;
        } catch (error) {
            console.error('Sign up failed:', error);
            throw error;
        }
    };

    const resetPassword = async (email: string) => {
        // For now, just log - backend implementation needed
        console.log(`Password reset requested for: ${email}`);
        // In production, call a backend endpoint
        return Promise.resolve();
    };

    const logout = async () => {
        try {
            await authService.logout();
        } catch (error) {
            console.error('Logout error:', error);
        } finally {
            setUser(null);
        }
    };

    const value: AuthContextType = {
        user,
        isAuthenticated: !!user,
        isAuthLoading,
        login,
        loginWithEmail,
        signUp,
        resetPassword,
        logout,
    };

    return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};
