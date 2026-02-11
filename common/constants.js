"""
Common constants for Arcord client (JavaScript)
"""

// Message types
export const MessageTypes = {
    TEXT: 'text',
    SYSTEM: 'system',
    ERROR: 'error'
};

// Configuration
export const Config = {
    MIN_USERNAME_LENGTH: 3,
    MIN_PASSWORD_LENGTH: 6,
    MAX_MESSAGE_LENGTH: 2000,
    POLL_INTERVAL: 1000
};

// API endpoints
export const API_ENDPOINTS = {
    LOGIN: '/api/login',
    REGISTER: '/api/register',
    LOGOUT: '/api/logout',
    MESSAGE: '/api/message',
    MESSAGES: '/api/messages',
    USERS: '/api/users'
};
