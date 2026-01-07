import React, { useEffect, useState } from 'react';
import { motion, AnimatePresence, Variants } from 'framer-motion';
import { useAuth } from '../contexts/AuthContext';
import { GoogleIcon, EmailIcon, LockIcon } from './icons';

declare global {
    interface Window {
        google: any;
    }
}

type AuthMode = 'signin' | 'signup' | 'forgot-password';

// Animation variants
const containerVariants: Variants = {
    hidden: { opacity: 0 },
    visible: {
        opacity: 1,
        transition: {
            staggerChildren: 0.1,
            delayChildren: 0.2,
        },
    },
};

const itemVariants: Variants = {
    hidden: { opacity: 0, y: 20 },
    visible: {
        opacity: 1,
        y: 0,
        transition: {
            type: 'spring' as const,
            stiffness: 100,
            damping: 12,
        },
    },
};

const shakeVariants = {
    shake: {
        x: [0, -10, 10, -10, 10, -5, 5, 0],
        transition: { duration: 0.5 },
    },
};

const floatingVariants: Variants = {
    animate: {
        y: [0, -10, 0],
        transition: {
            duration: 3,
            repeat: Infinity,
            ease: 'easeInOut' as const,
        },
    },
};

// Loading Spinner Component
const LoadingSpinner: React.FC = () => (
    <svg
        className="animate-spin h-5 w-5 text-white"
        xmlns="http://www.w3.org/2000/svg"
        fill="none"
        viewBox="0 0 24 24"
    >
        <circle
            className="opacity-25"
            cx="12"
            cy="12"
            r="10"
            stroke="currentColor"
            strokeWidth="4"
        />
        <path
            className="opacity-75"
            fill="currentColor"
            d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
        />
    </svg>
);

// Floating Background Shapes
const FloatingShapes: React.FC = () => (
    <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <motion.div
            variants={floatingVariants}
            animate="animate"
            className="absolute top-20 left-10 w-72 h-72 bg-purple-300 rounded-full mix-blend-multiply filter blur-xl opacity-70"
        />
        <motion.div
            variants={floatingVariants}
            animate="animate"
            style={{ animationDelay: '1s' }}
            className="absolute top-40 right-10 w-72 h-72 bg-yellow-300 rounded-full mix-blend-multiply filter blur-xl opacity-70"
        />
        <motion.div
            variants={floatingVariants}
            animate="animate"
            style={{ animationDelay: '2s' }}
            className="absolute -bottom-8 left-20 w-72 h-72 bg-pink-300 rounded-full mix-blend-multiply filter blur-xl opacity-70"
        />
        <motion.div
            variants={floatingVariants}
            animate="animate"
            style={{ animationDelay: '0.5s' }}
            className="absolute bottom-40 right-20 w-72 h-72 bg-blue-300 rounded-full mix-blend-multiply filter blur-xl opacity-70"
        />
    </div>
);

const LoginPage: React.FC = () => {
    const { login, loginWithEmail, signUp, resetPassword } = useAuth();
    const [authMode, setAuthMode] = useState<AuthMode>('signin');
    const [isGoogleLoaded, setIsGoogleLoaded] = useState(false);
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [providerId, setProviderId] = useState('');
    const [error, setError] = useState('');
    const [success, setSuccess] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [shouldShake, setShouldShake] = useState(false);

    useEffect(() => {
        const initializeGoogleSignIn = () => {
            if (window.google) {
                window.google.accounts.id.initialize({
                    client_id: '478917916703-3hqsffl6kdjnu7r61i9e33hh5mjrmq52.apps.googleusercontent.com',
                    callback: handleGoogleResponse,
                });

                window.google.accounts.id.renderButton(
                    document.getElementById('googleSignInButton'),
                    {
                        theme: 'outline',
                        size: 'large',
                        width: '100%',
                        text: 'continue_with',
                    }
                );

                setIsGoogleLoaded(true);
            }
        };

        if (window.google) {
            initializeGoogleSignIn();
        } else {
            const checkGoogle = setInterval(() => {
                if (window.google) {
                    initializeGoogleSignIn();
                    clearInterval(checkGoogle);
                }
            }, 100);

            return () => clearInterval(checkGoogle);
        }
    }, []);

    const handleGoogleResponse = async (response: any) => {
        try {
            setIsLoading(true);
            setError('');
            await login(response.credential);
        } catch (err) {
            setError('Failed to sign in with Google. Please try again.');
            triggerShake();
            console.error('Google sign-in error:', err);
        } finally {
            setIsLoading(false);
        }
    };

    const triggerShake = () => {
        setShouldShake(true);
        setTimeout(() => setShouldShake(false), 500);
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        setError('');
        setSuccess('');
        setIsLoading(true);

        try {
            if (authMode === 'signin') {
                await loginWithEmail(email, password);
            } else if (authMode === 'signup') {
                if (password !== confirmPassword) {
                    throw new Error('Passwords do not match.');
                }
                await signUp(name, email, password, providerId);
                setSuccess('Account successfully created! Please sign in below.');
                switchMode('signin');
                setEmail(email);
                setPassword('');
                setConfirmPassword('');
                setName('');
                setProviderId('');
            } else if (authMode === 'forgot-password') {
                await resetPassword(email);
                setSuccess('Password reset instructions have been sent to your email.');
                setEmail('');
            }
        } catch (err) {
            const errorMessage = err instanceof Error ? err.message : 'An error occurred. Please try again.';
            setError(errorMessage);
            triggerShake();
        } finally {
            setIsLoading(false);
        }
    };

    const switchMode = (mode: AuthMode) => {
        setAuthMode(mode);
        setError('');
        setSuccess('');
        setEmail('');
        setPassword('');
        setConfirmPassword('');
        setName('');
        setProviderId('');
    };

    const getTitle = () => {
        switch (authMode) {
            case 'signin':
                return 'Welcome Back';
            case 'signup':
                return 'Create Account';
            case 'forgot-password':
                return 'Reset Password';
        }
    };

    const getSubtitle = () => {
        switch (authMode) {
            case 'signin':
                return 'Sign in to access your schedule manager';
            case 'signup':
                return 'Create a new account to get started';
            case 'forgot-password':
                return 'Enter your email to reset your password';
        }
    };

    return (
        <div className="min-h-screen relative flex items-center justify-center p-4 overflow-hidden">
            {/* Animated Gradient Background */}
            <div
                className="absolute inset-0"
                style={{
                    background: 'linear-gradient(-45deg, #667eea, #764ba2, #6B8DD6, #8E37D7)',
                    backgroundSize: '400% 400%',
                    animation: 'gradientShift 15s ease infinite',
                }}
            />

            {/* Floating Background Shapes */}
            <FloatingShapes />

            {/* Main Content */}
            <motion.div
                initial="hidden"
                animate="visible"
                variants={containerVariants}
                className="relative z-10 max-w-md w-full space-y-8"
            >
                {/* Header */}
                <motion.div variants={itemVariants} className="text-center">
                    <motion.div
                        className="flex justify-center mb-4"
                        whileHover={{ scale: 1.1, rotate: 5 }}
                        transition={{ type: 'spring', stiffness: 300 }}
                    >
                        <div className="p-4 bg-white/20 backdrop-blur-sm rounded-2xl">
                            <svg className="w-12 h-12 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
                            </svg>
                        </div>
                    </motion.div>
                    <h2 className="text-3xl font-bold text-white mb-2 drop-shadow-lg">{getTitle()}</h2>
                    <p className="text-white/80">{getSubtitle()}</p>
                </motion.div>

                {/* Glassmorphism Card */}
                <motion.div
                    variants={itemVariants}
                    animate={shouldShake ? 'shake' : ''}
                    {...(shouldShake && { variants: { ...itemVariants, ...shakeVariants } })}
                    className="relative backdrop-blur-xl bg-white/10 rounded-3xl shadow-2xl p-8 space-y-6 border border-white/20"
                    style={{
                        boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
                    }}
                >
                    {/* Inner glow effect */}
                    <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-white/10 to-transparent pointer-events-none" />

                    {/* Google Sign-In Button - Only show for sign in */}
                    <AnimatePresence mode="wait">
                        {authMode === 'signin' && (
                            <motion.div
                                key="google-signin"
                                initial={{ opacity: 0, y: -10 }}
                                animate={{ opacity: 1, y: 0 }}
                                exit={{ opacity: 0, y: -10 }}
                                transition={{ duration: 0.2 }}
                            >
                                <motion.button
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                    type="button"
                                    onClick={() => {
                                        const googleBtn = document.querySelector('#googleSignInButton div[role="button"]') as HTMLElement;
                                        if (googleBtn) googleBtn.click();
                                    }}
                                    className="w-full flex items-center justify-center gap-3 py-3 px-4 bg-white/90 backdrop-blur-sm rounded-xl text-slate-700 font-medium hover:bg-white transition-all duration-300 shadow-lg hover:shadow-xl"
                                >
                                    <GoogleIcon />
                                    <span>Continue with Google</span>
                                </motion.button>

                                {/* Hidden Google Button */}
                                <div id="googleSignInButton" className="hidden"></div>

                                {/* Divider */}
                                <div className="relative mt-6">
                                    <div className="absolute inset-0 flex items-center">
                                        <div className="w-full border-t border-white/30"></div>
                                    </div>
                                    <div className="relative flex justify-center text-sm">
                                        <span className="px-4 bg-transparent text-white/70">Or continue with email</span>
                                    </div>
                                </div>
                            </motion.div>
                        )}
                    </AnimatePresence>

                    {/* Email/Password Form */}
                    <form onSubmit={handleSubmit} className="space-y-4 relative">
                        {/* Name field - only for sign up */}
                        <AnimatePresence mode="wait">
                            {authMode === 'signup' && (
                                <motion.div
                                    key="name-field"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.3 }}
                                >
                                    <label htmlFor="name" className="block text-sm font-medium text-white/90 mb-1">
                                        Full Name
                                    </label>
                                    <div className="relative group">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                            <svg className="h-5 w-5 text-white/50 group-focus-within:text-white transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
                                            </svg>
                                        </div>
                                        <input
                                            id="name"
                                            name="name"
                                            type="text"
                                            required
                                            value={name}
                                            onChange={(e) => setName(e.target.value)}
                                            className="block w-full pl-10 pr-3 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:ring-2 focus:ring-white/50 focus:border-transparent backdrop-blur-sm transition-all duration-300"
                                            placeholder="John Doe"
                                        />
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Provider ID field - only for sign up */}
                        <AnimatePresence mode="wait">
                            {authMode === 'signup' && (
                                <motion.div
                                    key="provider-field"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.3, delay: 0.1 }}
                                >
                                    <label htmlFor="providerId" className="block text-sm font-medium text-white/90 mb-1">
                                        Provider ID / Number
                                    </label>
                                    <div className="relative group">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                            <svg className="h-5 w-5 text-white/50 group-focus-within:text-white transition-colors" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
                                            </svg>
                                        </div>
                                        <input
                                            id="providerId"
                                            name="providerId"
                                            type="text"
                                            required
                                            value={providerId}
                                            onChange={(e) => setProviderId(e.target.value)}
                                            className="block w-full pl-10 pr-3 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:ring-2 focus:ring-white/50 focus:border-transparent backdrop-blur-sm transition-all duration-300"
                                            placeholder="P12345"
                                        />
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Email Field */}
                        <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.1 }}
                        >
                            <label htmlFor="email" className="block text-sm font-medium text-white/90 mb-1">
                                Email address
                            </label>
                            <div className="relative group">
                                <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                    <EmailIcon className="text-white/50 group-focus-within:text-white transition-colors" />
                                </div>
                                <input
                                    id="email"
                                    name="email"
                                    type="email"
                                    autoComplete="email"
                                    required
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="block w-full pl-10 pr-3 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:ring-2 focus:ring-white/50 focus:border-transparent backdrop-blur-sm transition-all duration-300"
                                    placeholder="you@example.com"
                                />
                            </div>
                        </motion.div>

                        {/* Password field - hide for forgot password */}
                        <AnimatePresence mode="wait">
                            {authMode !== 'forgot-password' && (
                                <motion.div
                                    key="password-field"
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ delay: 0.2 }}
                                >
                                    <label htmlFor="password" className="block text-sm font-medium text-white/90 mb-1">
                                        Password
                                    </label>
                                    <div className="relative group">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                            <LockIcon className="text-white/50 group-focus-within:text-white transition-colors" />
                                        </div>
                                        <input
                                            id="password"
                                            name="password"
                                            type="password"
                                            autoComplete={authMode === 'signin' ? 'current-password' : 'new-password'}
                                            required
                                            value={password}
                                            onChange={(e) => setPassword(e.target.value)}
                                            className="block w-full pl-10 pr-3 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:ring-2 focus:ring-white/50 focus:border-transparent backdrop-blur-sm transition-all duration-300"
                                            placeholder="Enter your password"
                                            minLength={6}
                                        />
                                    </div>
                                    {authMode === 'signup' && (
                                        <p className="mt-1 text-xs text-white/60">Must be at least 6 characters</p>
                                    )}
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Confirm Password field - only for sign up */}
                        <AnimatePresence mode="wait">
                            {authMode === 'signup' && (
                                <motion.div
                                    key="confirm-password-field"
                                    initial={{ opacity: 0, height: 0 }}
                                    animate={{ opacity: 1, height: 'auto' }}
                                    exit={{ opacity: 0, height: 0 }}
                                    transition={{ duration: 0.3, delay: 0.3 }}
                                >
                                    <label htmlFor="confirmPassword" className="block text-sm font-medium text-white/90 mb-1">
                                        Confirm Password
                                    </label>
                                    <div className="relative group">
                                        <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
                                            <LockIcon className="text-white/50 group-focus-within:text-white transition-colors" />
                                        </div>
                                        <input
                                            id="confirmPassword"
                                            name="confirmPassword"
                                            type="password"
                                            autoComplete="new-password"
                                            required
                                            value={confirmPassword}
                                            onChange={(e) => setConfirmPassword(e.target.value)}
                                            className="block w-full pl-10 pr-3 py-3 bg-white/10 border border-white/20 rounded-xl text-white placeholder-white/50 focus:ring-2 focus:ring-white/50 focus:border-transparent backdrop-blur-sm transition-all duration-300"
                                            placeholder="Confirm your password"
                                            minLength={6}
                                        />
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Success Message */}
                        <AnimatePresence>
                            {success && (
                                <motion.div
                                    initial={{ opacity: 0, y: -10, height: 0 }}
                                    animate={{ opacity: 1, y: 0, height: 'auto' }}
                                    exit={{ opacity: 0, y: -10, height: 0 }}
                                    className="bg-green-500/20 backdrop-blur-sm border border-green-400/30 text-green-100 px-4 py-3 rounded-xl text-sm"
                                >
                                    <div className="flex items-center gap-2">
                                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
                                        </svg>
                                        {success}
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Error Message */}
                        <AnimatePresence>
                            {error && (
                                <motion.div
                                    initial={{ opacity: 0, y: -10, height: 0 }}
                                    animate={{ opacity: 1, y: 0, height: 'auto' }}
                                    exit={{ opacity: 0, y: -10, height: 0 }}
                                    className="bg-red-500/20 backdrop-blur-sm border border-red-400/30 text-red-100 px-4 py-3 rounded-xl text-sm"
                                >
                                    <div className="flex items-center gap-2">
                                        <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                                        </svg>
                                        {error}
                                    </div>
                                </motion.div>
                            )}
                        </AnimatePresence>

                        {/* Submit Button */}
                        <motion.button
                            type="submit"
                            disabled={isLoading}
                            whileHover={{ scale: 1.02, boxShadow: '0 20px 40px rgba(0,0,0,0.3)' }}
                            whileTap={{ scale: 0.98 }}
                            className="w-full flex justify-center items-center gap-2 py-3 px-4 rounded-xl text-white font-semibold transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed"
                            style={{
                                background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                                boxShadow: '0 10px 30px rgba(102, 126, 234, 0.4)',
                            }}
                        >
                            {isLoading ? (
                                <LoadingSpinner />
                            ) : authMode === 'signin' ? (
                                <>
                                    <span>Sign in</span>
                                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M14 5l7 7m0 0l-7 7m7-7H3" />
                                    </svg>
                                </>
                            ) : authMode === 'signup' ? (
                                'Create account'
                            ) : (
                                'Send reset link'
                            )}
                        </motion.button>
                    </form>

                    {/* Footer Links */}
                    <div className="text-center space-y-2 relative">
                        {authMode === 'signin' && (
                            <>
                                <motion.button
                                    whileHover={{ scale: 1.05 }}
                                    onClick={() => switchMode('forgot-password')}
                                    className="text-sm text-white/70 hover:text-white block w-full transition-colors"
                                >
                                    Forgot your password?
                                </motion.button>
                                <p className="text-sm text-white/70">
                                    Don't have an account?{' '}
                                    <motion.button
                                        whileHover={{ scale: 1.05 }}
                                        onClick={() => switchMode('signup')}
                                        className="text-white font-semibold hover:underline"
                                    >
                                        Sign up
                                    </motion.button>
                                </p>
                            </>
                        )}
                        {authMode === 'signup' && (
                            <p className="text-sm text-white/70">
                                Already have an account?{' '}
                                <motion.button
                                    whileHover={{ scale: 1.05 }}
                                    onClick={() => switchMode('signin')}
                                    className="text-white font-semibold hover:underline"
                                >
                                    Sign in
                                </motion.button>
                            </p>
                        )}
                        {authMode === 'forgot-password' && (
                            <p className="text-sm text-white/70">
                                Remember your password?{' '}
                                <motion.button
                                    whileHover={{ scale: 1.05 }}
                                    onClick={() => switchMode('signin')}
                                    className="text-white font-semibold hover:underline"
                                >
                                    Sign in
                                </motion.button>
                            </p>
                        )}
                    </div>
                </motion.div>

                {/* Security Notice */}
                <motion.p
                    variants={itemVariants}
                    className="text-center text-xs text-white/50"
                >
                    By signing in, you agree to our Terms of Service and Privacy Policy
                </motion.p>
            </motion.div>

            {/* CSS for gradient animation */}
            <style>{`
                @keyframes gradientShift {
                    0% { background-position: 0% 50%; }
                    50% { background-position: 100% 50%; }
                    100% { background-position: 0% 50%; }
                }
            `}</style>
        </div>
    );
};

export default LoginPage;
