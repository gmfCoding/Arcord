/**
 * Arcord Chat Client v2.0
 * Enhanced with servers, channels, permissions, and file uploads
 */

// Configuration
const API_BASE = window.location.origin;
const POLL_INTERVAL = 1000;

// State
let currentUser = null;
let authToken = null;
let userId = null;
let currentServerId = null;
let currentChannelId = null;
let currentDmUserId = null;
let isDmMode = false;
let lastMessageId = 0;
let pollInterval = null;
let servers = [];
let channels = [];
let dmConversations = [];
let attachments = [];

// DOM Elements
const authScreen = document.getElementById('auth-screen');
const chatScreen = document.getElementById('chat-screen');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const messageForm = document.getElementById('message-form');
const messagesContainer = document.getElementById('messages-container');
const messageInput = document.getElementById('message-input');
const currentUserSpan = document.getElementById('current-user');
const serversList = document.getElementById('servers-list');
const channelsContainer = document.getElementById('channels-container');
const serverNameElem = document.getElementById('server-name');
const channelNameElem = document.getElementById('channel-name');
const fileInput = document.getElementById('file-input');
const attachmentPreview = document.getElementById('attachment-preview');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    // Check if user is already logged in
    const savedToken = localStorage.getItem('authToken');
    const savedUser = localStorage.getItem('username');
    const savedUserId = localStorage.getItem('userId');
    
    if (savedToken && savedUser) {
        authToken = savedToken;
        currentUser = savedUser;
        userId = parseInt(savedUserId);
        showChatScreen();
    }
    
    // Event Listeners
    loginForm.addEventListener('submit', handleLogin);
    registerForm.addEventListener('submit', handleRegister);
    messageForm.addEventListener('submit', handleSendMessage);
    fileInput.addEventListener('change', handleFileSelect);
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
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            currentUser = data.username;
            authToken = data.token;
            userId = data.user_id;
            
            localStorage.setItem('username', currentUser);
            localStorage.setItem('authToken', authToken);
            localStorage.setItem('userId', userId);
            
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
    
    if (password !== confirmPassword) {
        showError('register-error', 'Passwords do not match');
        return;
    }
    
    try {
        const response = await fetch(`${API_BASE}/api/register`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            currentUser = data.username;
            authToken = data.token;
            userId = data.user_id;
            
            localStorage.setItem('username', currentUser);
            localStorage.setItem('authToken', authToken);
            localStorage.setItem('userId', userId);
            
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
            headers: {'Authorization': `Bearer ${authToken}`}
        });
    } catch (error) {
        console.error('Logout error:', error);
    }
    
    // Clear state
    currentUser = null;
    authToken = null;
    userId = null;
    currentServerId = null;
    currentChannelId = null;
    lastMessageId = 0;
    servers = [];
    channels = [];
    
    localStorage.clear();
    
    if (pollInterval) {
        clearInterval(pollInterval);
        pollInterval = null;
    }
    
    messagesContainer.innerHTML = '<div class="welcome-message"><h3>Welcome to Arcord v2.0!</h3><p>Select a channel to start chatting</p></div>';
    
    chatScreen.classList.add('hidden');
    authScreen.classList.remove('hidden');
    
    loginForm.reset();
    registerForm.reset();
}

// ===== Servers =====

async function loadServers() {
    try {
        const response = await fetch(`${API_BASE}/api/servers`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            servers = data.servers;
            displayServers();
        } else if (response.status === 401) {
            logout();
        }
    } catch (error) {
        console.error('Load servers error:', error);
    }
}

function displayServers() {
    serversList.innerHTML = '';
    
    servers.forEach(server => {
        const serverDiv = document.createElement('div');
        serverDiv.className = 'server-icon';
        if (server.id === currentServerId) {
            serverDiv.classList.add('active');
        }
        
        // Use first letter of server name as icon
        serverDiv.textContent = server.name.charAt(0).toUpperCase();
        serverDiv.title = server.name;
        serverDiv.onclick = () => selectServer(server.id);
        
        serversList.appendChild(serverDiv);
    });
}

async function selectServer(serverId) {
    currentServerId = serverId;
    currentChannelId = null;
    currentDmUserId = null;
    isDmMode = false;
    lastMessageId = 0;
    
    const server = servers.find(s => s.id === serverId);
    if (server) {
        serverNameElem.textContent = server.name;
        // Update invite code display
        const inviteCodeElem = document.getElementById('invite-code');
        if (inviteCodeElem && server.invite_code) {
            inviteCodeElem.textContent = server.invite_code;
        }
    }
    
    // Remove DM button active state
    document.querySelector('.dm-button').classList.remove('active');
    
    displayServers();
    await loadChannels();
}

function showCreateServerDialog() {
    document.getElementById('create-server-dialog').classList.remove('hidden');
    showCreateServerForm(); // Default to create tab
    document.getElementById('server-name-input').focus();
}

function hideCreateServerDialog() {
    document.getElementById('create-server-dialog').classList.add('hidden');
    document.getElementById('create-server-form').reset();
    document.getElementById('join-server-form').reset();
    document.getElementById('join-server-error').textContent = '';
}

function showCreateServerForm() {
    // Toggle tabs
    document.getElementById('create-server-tab').classList.add('active');
    document.getElementById('join-server-tab').classList.remove('active');
    
    // Toggle forms
    document.getElementById('create-server-form').classList.remove('hidden');
    document.getElementById('join-server-form').classList.add('hidden');
}

function showJoinServerForm() {
    // Toggle tabs
    document.getElementById('create-server-tab').classList.remove('active');
    document.getElementById('join-server-tab').classList.add('active');
    
    // Toggle forms
    document.getElementById('create-server-form').classList.add('hidden');
    document.getElementById('join-server-form').classList.remove('hidden');
    
    document.getElementById('invite-code-input').focus();
}

function toggleServerInfo() {
    const serverInfo = document.getElementById('server-info');
    serverInfo.classList.toggle('hidden');
}

function copyInviteCode() {
    const inviteCode = document.getElementById('invite-code').textContent;
    navigator.clipboard.writeText(inviteCode).then(() => {
        alert('Invite code copied to clipboard!');
    }).catch(err => {
        console.error('Failed to copy:', err);
    });
}

document.getElementById('create-server-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const name = document.getElementById('server-name-input').value.trim();
    const description = document.getElementById('server-description-input').value.trim();
    const password = document.getElementById('server-password-input').value;
    
    try {
        const response = await fetch(`${API_BASE}/api/servers`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ name, description, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            hideCreateServerDialog();
            await loadServers();
            selectServer(data.server.id);
        } else {
            alert(data.error || 'Failed to create server');
        }
    } catch (error) {
        console.error('Create server error:', error);
        alert('Failed to create server');
    }
});

document.getElementById('join-server-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const inviteCode = document.getElementById('invite-code-input').value.trim().toUpperCase();
    const password = document.getElementById('join-password-input').value;
    const errorElem = document.getElementById('join-server-error');
    
    errorElem.textContent = '';
    
    try {
        const response = await fetch(`${API_BASE}/api/servers/join`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ invite_code: inviteCode, password })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            hideCreateServerDialog();
            await loadServers();
            selectServer(data.server.id);
        } else {
            errorElem.textContent = data.error || 'Failed to join server';
        }
    } catch (error) {
        console.error('Join server error:', error);
        errorElem.textContent = 'Failed to join server';
    }
});

// ===== Direct Messages =====

function showDirectMessages() {
    isDmMode = true;
    currentServerId = null;
    currentChannelId = null;
    currentDmUserId = null;
    lastMessageId = 0;
    
    // Update UI
    displayServers();
    document.querySelector('.dm-button').classList.add('active');
    
    // Update sidebar
    serverNameElem.textContent = 'Direct Messages';
    document.getElementById('server-info').classList.add('hidden');
    
    // Load and display DM conversations
    loadDmConversations();
}

async function loadDmConversations() {
    try {
        const response = await fetch(`${API_BASE}/api/dms`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            dmConversations = data.conversations;
            displayDmConversations();
        }
    } catch (error) {
        console.error('Load DM conversations error:', error);
    }
}

function displayDmConversations() {
    const channelsContainer = document.getElementById('channels-container');
    channelsContainer.innerHTML = '';
    
    if (dmConversations.length === 0) {
        channelsContainer.innerHTML = '<div style="padding: 16px; text-align: center; color: var(--text-secondary);">No conversations yet.<br><button class="btn-primary" style="margin-top: 12px;" onclick="showNewDmDialog()">Start a conversation</button></div>';
        return;
    }
    
    dmConversations.forEach(conv => {
        const convDiv = document.createElement('div');
        convDiv.className = 'dm-conversation';
        if (currentDmUserId === conv.other_user_id) {
            convDiv.classList.add('active');
        }
        
        const avatarInitial = conv.username ? conv.username.charAt(0).toUpperCase() : '?';
        
        convDiv.innerHTML = `
            <div class="dm-avatar">${avatarInitial}</div>
            <div class="dm-info">
                <div class="dm-username">${conv.username}</div>
                ${conv.last_message ? `<div class="dm-last-message">${conv.last_message.substring(0, 30)}${conv.last_message.length > 30 ? '...' : ''}</div>` : ''}
            </div>
            ${conv.unread_count > 0 ? `<span class="dm-unread-badge">${conv.unread_count}</span>` : ''}
        `;
        
        convDiv.onclick = () => selectDmConversation(conv.other_user_id, conv.username);
        channelsContainer.appendChild(convDiv);
    });
    
    // Add new DM button
    const newDmBtn = document.createElement('button');
    newDmBtn.className = 'btn-primary';
    newDmBtn.style.margin = '12px';
    newDmBtn.textContent = '+ New Message';
    newDmBtn.onclick = showNewDmDialog;
    channelsContainer.appendChild(newDmBtn);
}

async function selectDmConversation(otherUserId, username) {
    currentDmUserId = otherUserId;
    currentChannelId = null;
    currentServerId = null;
    lastMessageId = 0;
    isDmMode = true;
    
    // Update UI
    displayDmConversations();
    document.getElementById('channel-name').textContent = username;
    messagesContainer.innerHTML = '';
    
    // Load messages
    await loadDmMessages();
    
    // Start polling
    startPolling();
}

async function loadDmMessages() {
    if (!currentDmUserId) return;
    
    try {
        const response = await fetch(`${API_BASE}/api/dms/${currentDmUserId}/messages?since=${lastMessageId}`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            data.messages.forEach(msg => {
                displayMessage(msg);
                lastMessageId = Math.max(lastMessageId, msg.id);
            });
            scrollToBottom();
        }
    } catch (error) {
        console.error('Load DM messages error:', error);
    }
}

function showNewDmDialog() {
    document.getElementById('new-dm-dialog').classList.remove('hidden');
    document.getElementById('user-search-input').focus();
}

function hideNewDmDialog() {
    document.getElementById('new-dm-dialog').classList.add('hidden');
    document.getElementById('user-search-input').value = '';
    document.getElementById('user-search-results').classList.add('hidden');
}

// User search functionality
let searchTimeout = null;
document.getElementById('user-search-input').addEventListener('input', (e) => {
    const query = e.target.value.trim();
    
    clearTimeout(searchTimeout);
    
    if (query.length < 2) {
        document.getElementById('user-search-results').classList.add('hidden');
        return;
    }
    
    searchTimeout = setTimeout(() => searchUsers(query), 300);
});

async function searchUsers(query) {
    try {
        const response = await fetch(`${API_BASE}/api/users/search?q=${encodeURIComponent(query)}`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            displaySearchResults(data.users);
        }
    } catch (error) {
        console.error('Search users error:', error);
    }
}

function displaySearchResults(users) {
    const resultsContainer = document.getElementById('user-search-results');
    
    if (users.length === 0) {
        resultsContainer.innerHTML = '<div style="padding: 12px; color: var(--text-secondary);">No users found</div>';
        resultsContainer.classList.remove('hidden');
        return;
    }
    
    resultsContainer.innerHTML = '';
    users.forEach(user => {
        const resultDiv = document.createElement('div');
        resultDiv.className = 'search-result-item';
        
        const avatarInitial = user.username.charAt(0).toUpperCase();
        
        resultDiv.innerHTML = `
            <div class="search-result-avatar">${avatarInitial}</div>
            <div class="search-result-username">${user.username}</div>
        `;
        
        resultDiv.onclick = () => startDmWithUser(user.id, user.username);
        resultsContainer.appendChild(resultDiv);
    });
    
    resultsContainer.classList.remove('hidden');
}

function startDmWithUser(otherUserId, username) {
    hideNewDmDialog();
    selectDmConversation(otherUserId, username);
}

// ===== Channels =====

async function loadChannels() {
    if (!currentServerId) return;
    
    try {
        const response = await fetch(`${API_BASE}/api/servers/${currentServerId}/channels`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            channels = data.channels;
            displayChannels();
            
            if (channels.length > 0 && !currentChannelId) {
                selectChannel(channels[0].id);
            }
        }
    } catch (error) {
        console.error('Load channels error:', error);
    }
}

function displayChannels() {
    channelsContainer.innerHTML = '';
    
    channels.forEach(channel => {
        const channelDiv = document.createElement('div');
        channelDiv.className = 'channel-item';
        if (channel.id === currentChannelId) {
            channelDiv.classList.add('active');
        }
        
        channelDiv.innerHTML = `
            <span class="channel-icon">#</span>
            <span>${escapeHtml(channel.name)}</span>
        `;
        channelDiv.onclick = () => selectChannel(channel.id);
        
        channelsContainer.appendChild(channelDiv);
    });
}

async function selectChannel(channelId) {
    currentChannelId = channelId;
    lastMessageId = 0;
    
    const channel = channels.find(c => c.id === channelId);
    if (channel) {
        channelNameElem.textContent = channel.name;
    }
    
    displayChannels();
    messagesContainer.innerHTML = '';
    await loadMessages();
    
    if (pollInterval) {
        clearInterval(pollInterval);
    }
    pollInterval = setInterval(loadMessages, POLL_INTERVAL);
}

function showCreateChannelDialog() {
    if (!currentServerId) {
        alert('Please select a server first');
        return;
    }
    document.getElementById('create-channel-dialog').classList.remove('hidden');
    document.getElementById('channel-name-input').focus();
}

function hideCreateChannelDialog() {
    document.getElementById('create-channel-dialog').classList.add('hidden');
    document.getElementById('create-channel-form').reset();
}

document.getElementById('create-channel-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const name = document.getElementById('channel-name-input').value.trim();
    const description = document.getElementById('channel-description-input').value.trim();
    
    try {
        const response = await fetch(`${API_BASE}/api/servers/${currentServerId}/channels`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ name, description })
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            hideCreateChannelDialog();
            await loadChannels();
            selectChannel(data.channel.id);
        } else {
            alert(data.error || 'Failed to create channel');
        }
    } catch (error) {
        console.error('Create channel error:', error);
        alert('Failed to create channel');
    }
});

// ===== Messages =====

async function handleSendMessage(e) {
    e.preventDefault();
    
    if (!currentChannelId && !currentDmUserId) {
        alert('Please select a channel or conversation first');
        return;
    }
    
    const content = messageInput.value.trim();
    
    if (!content && attachments.length === 0) return;
    
    try {
        let url, method = 'POST';
        
        if (isDmMode && currentDmUserId) {
            // Send DM
            url = `${API_BASE}/api/dms/${currentDmUserId}/messages`;
        } else {
            // Send channel message
            url = `${API_BASE}/api/servers/${currentServerId}/channels/${currentChannelId}/messages`;
        }
        
        const response = await fetch(url, {
            method,
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${authToken}`
            },
            body: JSON.stringify({ content, attachments })
        });
        
        if (response.ok) {
            messageInput.value = '';
            attachments = [];
            attachmentPreview.innerHTML = '';
        } else {
            const data = await response.json();
            alert(data.error || 'Failed to send message');
        }
    } catch (error) {
        console.error('Send message error:', error);
        alert('Failed to send message');
    }
}

async function loadMessages() {
    if (isDmMode && currentDmUserId) {
        await loadDmMessages();
        return;
    }
    
    if (!currentChannelId) return;
    
    try {
        const response = await fetch(`${API_BASE}/api/servers/${currentServerId}/channels/${currentChannelId}/messages?since=${lastMessageId}`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            
            if (data.messages && data.messages.length > 0) {
                data.messages.forEach(msg => {
                    displayMessage(msg);
                    lastMessageId = Math.max(lastMessageId, msg.id);
                });
                
                messagesContainer.scrollTop = messagesContainer.scrollHeight;
            }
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
    const timestamp = formatTimestamp(msg.created_at);
    const avatar = msg.username.charAt(0).toUpperCase();
    
    let attachmentHtml = '';
    if (msg.attachments && msg.attachments.length > 0) {
        attachmentHtml = msg.attachments.map(att => 
            `<div class="message-attachment">
                <img src="${escapeHtml(att.path)}" alt="${escapeHtml(att.filename)}">
            </div>`
        ).join('');
    }
    
    messageDiv.innerHTML = `
        <div class="message-header">
            <div class="message-avatar">${avatar}</div>
            <span class="message-username ${usernameClass}">${escapeHtml(msg.username)}</span>
            <span class="message-timestamp">${timestamp}</span>
        </div>
        <div class="message-content">${msg.content}</div>
        ${attachmentHtml}
    `;
    
    messagesContainer.appendChild(messageDiv);
}

// ===== File Upload =====

function selectAttachment() {
    fileInput.click();
}

async function handleFileSelect(e) {
    const files = e.target.files;
    if (!files.length) return;
    
    for (let file of files) {
        await uploadAttachment(file);
    }
    
    fileInput.value = '';
}

async function uploadAttachment(file) {
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/api/upload/attachment`, {
            method: 'POST',
            headers: {'Authorization': `Bearer ${authToken}`},
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            attachments.push({
                path: data.path,
                filename: data.filename
            });
            displayAttachmentPreview(data.path, data.filename);
        } else {
            alert(data.error || 'Failed to upload file');
        }
    } catch (error) {
        console.error('Upload error:', error);
        alert('Failed to upload file');
    }
}

function displayAttachmentPreview(path, filename) {
    const previewDiv = document.createElement('div');
    previewDiv.className = 'attachment-item';
    previewDiv.innerHTML = `
        <img src="${escapeHtml(path)}" alt="${escapeHtml(filename)}">
        <button class="attachment-remove" onclick="removeAttachment('${path}')">×</button>
    `;
    attachmentPreview.appendChild(previewDiv);
}

function removeAttachment(path) {
    attachments = attachments.filter(att => att.path !== path);
    displayAllAttachments();
}

function displayAllAttachments() {
    attachmentPreview.innerHTML = '';
    attachments.forEach(att => displayAttachmentPreview(att.path, att.filename));
}

// ===== Profile =====

function showProfileDialog() {
    document.getElementById('profile-dialog').classList.remove('hidden');
    document.getElementById('profile-username').value = currentUser;
    
    const profilePic = document.getElementById('profile-picture');
    profilePic.textContent = currentUser.charAt(0).toUpperCase();
}

function hideProfileDialog() {
    document.getElementById('profile-dialog').classList.add('hidden');
}

function uploadProfilePicture() {
    document.getElementById('profile-picture-input').click();
}

document.getElementById('profile-picture-input').addEventListener('change', async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    
    const formData = new FormData();
    formData.append('file', file);
    
    try {
        const response = await fetch(`${API_BASE}/api/upload/profile`, {
            method: 'POST',
            headers: {'Authorization': `Bearer ${authToken}`},
            body: formData
        });
        
        const data = await response.json();
        
        if (response.ok && data.success) {
            const profilePic = document.getElementById('profile-picture');
            profilePic.innerHTML = `<img src="${data.path}" alt="Profile" 
                style="width: 100%; height: 100%; object-fit: cover; border-radius: 50%;">`;
        } else {
            alert(data.error || 'Failed to upload profile picture');
        }
    } catch (error) {
        console.error('Upload profile picture error:', error);
        alert('Failed to upload profile picture');
    }
});

// ===== Emoji =====

function toggleEmojiPicker() {
    const picker = document.getElementById('emoji-picker');
    picker.classList.toggle('hidden');
    
    if (!picker.classList.contains('hidden')) {
        loadEmojis();
    }
}

async function loadEmojis() {
    if (!currentServerId) return;
    
    try {
        const response = await fetch(`${API_BASE}/api/servers/${currentServerId}/emojis`, {
            headers: {'Authorization': `Bearer ${authToken}`}
        });
        
        if (response.ok) {
            const data = await response.json();
            displayEmojis(data.emojis);
        }
    } catch (error) {
        console.error('Load emojis error:', error);
    }
}

function displayEmojis(emojis) {
    const picker = document.getElementById('emoji-picker');
    
    if (emojis.length === 0) {
        picker.innerHTML = '<p style="color: var(--text-secondary);">No custom emojis yet. Server managers can add them!</p>';
        return;
    }
    
    picker.innerHTML = `
        <div class="emoji-section">
            <h4>Custom Emojis</h4>
            <div class="emoji-grid"></div>
        </div>
    `;
    
    const grid = picker.querySelector('.emoji-grid');
    
    emojis.forEach(emoji => {
        const emojiDiv = document.createElement('div');
        emojiDiv.className = 'emoji-item';
        emojiDiv.title = `:${emoji.name}:`;
        emojiDiv.innerHTML = `<img src="/uploads/emojis/${emoji.image_path.split('/').pop()}" alt="${emoji.name}">`;
        emojiDiv.onclick = () => insertEmoji(emoji.name);
        grid.appendChild(emojiDiv);
    });
}

function insertEmoji(emojiName) {
    messageInput.value += `:${emojiName}: `;
    messageInput.focus();
    toggleEmojiPicker();
}

// ===== UI Helpers =====

function showChatScreen() {
    authScreen.classList.add('hidden');
    chatScreen.classList.remove('hidden');
    
    currentUserSpan.textContent = currentUser;
    messageInput.focus();
    
    loadServers();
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

function toggleServerMenu() {
    // Placeholder for server settings menu
    alert('Server settings coming soon!');
}

// Close modals when clicking outside
window.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        e.target.classList.add('hidden');
    }
});
