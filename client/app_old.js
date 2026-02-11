/**
 * Arcord Chat Client
 * Handles authentication and messaging
 */

// Configuration
const API_BASE = window.location.origin;
const POLL_INTERVAL = 1000; // Poll for messages every 1 second

// State
let currentUser = null;
let authToken = null;
let lastMessageId = 0;
let pollInterval = null;

// DOM Elements
const authScreen = document.getElementById('auth-screen');
const chatScreen = document.getElementById('chat-screen');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const messageForm = document.getElementById('message-form');
const messagesContainer = document.getElementById('messages-container');
const messageInput = document.getElementById('message-input');
const currentUserSpan = document.getElementById('current-user');
const usersContainer = document.getElementById('users-container');
const usersList = document.getElementById('users-list');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Check if user is already logged in
    const savedToken = localStorage.getItem('authToken');
    const savedUser = localStorage.getItem('username');
    
    if (savedToken && savedUser) {
        authToken = savedToken;
        currentUser = savedUser;
        showChatScreen();
    }
    
    // Event Listeners
    loginForm.addEventListener('submit', handleLogin);
    registerForm.addEventListener('submit', handleRegister);
    messageForm.addEventListener('submit', handleSendMessage);
});

// ===== Authentication =====

function showLoginForm() {
    document.getElementById('login-tab').classList.add('active');
    document.getElementById('register-tab').classList.remove('active');
    loginForm.classList.remove('hidden');
    registerForm.classList.add('hidden');
    clearError('login-error');
}

function showRegisterForm() {
    document.getElementById('register-tab').classList.add('active');
    document.getElementById('login-tab').classList.remove('active');
    registerForm.classList.remove('hidden');
    loginForm.classList.add('hidden');
    clearError('register-error');
}

async function handleLogin(e) {
    e.preventDefault();
    
    const username = document.getElementById('login-username').value.trim();
    const password = document.getElementById('login-password').value;
    
    try {
        const response = await fetch(`${API_BASE}/api/login`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            currentUser = data.username;
            authToken = data.token;
            
            // Save to localStorage
            localStorage.setItem('username', currentUser);
            localStorage.setItem('authToken', authToken);
            
            showChatScreen();
        } else {
            showError('login-error', data.error || 'Login failed');
        }
    } catch (error) {
        showError('login-error', 'Connection error. Please try again.');
        console.error('Login error:', error);
    }
}

async function handleRegister(e) {
    e.preventDefault();
    
    const username = document.getElementById('register-username').value.trim();
    const password = document.getElementById('register-password').value;
    const confirmPassword = document.getElementById('register-password-confirm').value;
    
    // Validation
    if (password !== confirmPassword) {
        showError('register-error', 'Passwords do not match');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/api/register`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            currentUser = data.username;
            authToken = data.token;
            
            // Save to localStorage
            localStorage.setItem('username', currentUser);
            localStorage.setItem('authToken', authToken);
            
            showChatScreen();
        } else {
            showError('register-error', data.error || 'Registration failed');
        }
    } catch (error) {
        showError('register-error', 'Connection error. Please try again.');
        console.error('Register error:', error);
    }
}

async function logout() {
    try {
        await fetch(`${API_BASE}/api/logout`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
    } catch (error) {
        console.error('Logout error:', error);
    }
    
    // Clear state
    currentUser = null;
    authToken = null;
    lastMessageId = 0;
    
    // Clear storage
    localStorage.removeItem('username');
    localStorage.removeItem('authToken');
    
    // Stop polling
    if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
    
    // Clear messages
    messagesContainer.innerHTML = '<div class="welcome-message"><h3>Welcome to Arcord!</h3><p>Start chatting with other users</p></div>';
    
    // Show auth screen
    chatScreen.classList.add('hidden');
    authScreen.classList.remove('hidden');
    
    // Reset forms
    loginForm.reset();
    registerForm.reset();
}

// ===== Messaging =====

async function handleSendMessage(e) {
    e.preventDefault();
    
    const message = messageInput.value.trim();
    
    if (!message) return;
    
    try {
        const response = await fetch(`${API_BASE}/api/message`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ message })
        });
        
        if (response.ok) {
            messageInput.value = '';
            // Message will appear when we poll for new messages
        } else {
            const data = await response.json();
            alert(data.error || 'Failed to send message');
        }
    } catch (error) {
        console.error('Send message error:', error);
        alert('Connection error. Please try again.');
    }
}

async function loadMessages() {
    try {
        const response = await fetch(`${API_BASE}/api/messages?since=${lastMessageId}`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            
            if (data.messages && data.messages.length > 0) {
                // Remove welcome message if it exists
                const welcomeMsg = messagesContainer.querySelector('.welcome-message');
                if (welcomeMsg) {
                    welcomeMsg.remove();
                }
                
                data.messages.forEach(msg => {
                    displayMessage(msg);
                    lastMessageId = Math.max(lastMessageId, msg.id);
                });
                
                // Scroll to bottom
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
        } else if (response.status === 401) {
            // Token expired
            logout();
        }
    } catch (error) {
        console.error('Load messages error:', error);
    }
}

function displayMessage(msg) {
    const messageDiv = document.createElement('div');
    messageDiv.className = 'message';
    
    const isOwnMessage = msg.username === currentUser;
    const usernameClass = isOwnMessage ? 'own-message' : '';
    
    const timestamp = formatTimestamp(msg.timestamp);
    
    messageDiv.innerHTML = `
        <div class="message-header">
            <span class="message-username ${usernameClass}">${escapeHtml(msg.username)}</span>
            <span class="message-timestamp">${timestamp}</span>
        </div>
        <div class="message-content">${escapeHtml(msg.message)}</div>
    `;
    
    messagesContainer.appendChild(messageDiv);
}

async function loadUsers() {
    try {
        const response = await fetch(`${API_BASE}/api/users`, {
            headers: {
                'Authorization': `Bearer ${authToken}`
            }
        });
        
        if (response.ok) {
            const data = await response.json();
            displayUsers(data.users);
        }
    } catch (error) {
        console.error('Load users error:', error);
    }
}

function displayUsers(users) {
    usersContainer.innerHTML = '';
    
    users.forEach(username => {
        const userDiv = document.createElement('div');
        userDiv.className = 'user-item';
        userDiv.textContent = username;
        usersContainer.appendChild(userDiv);
    });
}

function toggleUsersList() {
    usersList.classList.toggle('hidden');
    
    if (!usersList.classList.contains('hidden')) {
        loadUsers();
    }
}

// ===== UI Helpers =====

function showChatScreen() {
    authScreen.classList.add('hidden');
    chatScreen.classList.remove('hidden');
    
    currentUserSpan.textContent = currentUser;
    messageInput.focus();
    
    // Start polling for messages
    loadMessages();
    pollInterval = setInterval(loadMessages, POLL_INTERVAL);
    
    // Load users list
    loadUsers();
}

function showError(elementId, message) {
    const errorElement = document.getElementById(elementId);
    errorElement.textContent = message;
    errorElement.classList.add('show');
}

function clearError(elementId) {
    const errorElement = document.getElementById(elementId);
    errorElement.textContent = '';
    errorElement.classList.remove('show');
}

function formatTimestamp(isoString) {
    const date = new Date(isoString);
    const now = new Date();
    
    const isToday = date.toDateString() === now.toDateString();
    
    const timeStr = date.toLocaleTimeString('en-US', {
        hour: '2-digit',
        minute: '2-digit'
    });
    
    if (isToday) {
        return timeStr;
    } else {
        return `${date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' })} ${timeStr}`;
    }
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}
