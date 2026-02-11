# Arcord - Instant Messaging Web App v2.0

🗨️ A powerful real-time chat application with client-server architecture, built with Python and vanilla JavaScript.

## Features

### Core Features
- 🔐 **User Authentication** - Secure registration and login with password hashing
- 🏢 **Multiple Servers** - Create and join multiple servers with independent channels
- 📺 **Channels** - Text channels within each server for organized conversations
- 💬 **Instant Messaging** - Real-time chat with automatic message polling
- 🔒 **Permissions System** - Granular permissions (view, message, manage, create/delete channels)
- 📁 **File Uploads** - Upload images, GIFs, and attachments to messages
- 👤 **Profile Pictures** - Upload and display custom profile pictures
- 😊 **Custom Emojis** - Server-specific custom emojis with `:emoji_name:` syntax
- 🎨 **Modern UI** - Discord-inspired dark theme interface
- 📱 **Responsive Design** - Works on desktop and mobile devices
- 💾 **SQLite Database** - Persistent data storage

## Architecture

The project is organized into three main components:

```
Arcord/
├── client/              # Frontend web application
│   ├── index.html       # Main HTML structure with modals
│   ├── style.css        # UI styling (Discord-inspired theme)
│   └── app.js           # Client-side logic and API integration
├── server/              # Backend Python server
│   ├── server.py        # Enhanced HTTP server with full API
│   ├── database.py      # SQLite database layer
│   ├── arcord.db        # SQLite database file (created on first run)
│   └── uploads/         # File uploads directory
│       ├── profile_pictures/
│       ├── attachments/
│       └── emojis/
└── common/              # Shared utilities and constants
    ├── constants.py     # Python constants
    └── constants.js     # JavaScript constants
```

## Getting Started

### Prerequisites

- Python 3.7 or higher
- A modern web browser

### Installation & Running

1. **Navigate to the server directory:**
   ```bash
   cd server
   ```

2. **Start the server:**
   ```bash
   python3 server.py
   ```

3. **Access the application:**
   Open your browser and navigate to:
   ```
   http://localhost:8000
   ```

The server will start on port 8000 by default and serve both the API and static client files.

## Usage

### First Time Users

1. Click the **Register** tab
2. Choose a username (minimum 3 characters)
3. Create a password (minimum 6 characters)
4. Click **Create Account**

### Existing Users

1. Enter your username and password
2. Click **Login**

### Using Servers and Channels

1. Upon registration, a default server is created for you
2. Click on a server icon in the left sidebar to switch servers
3. Click **+** button at bottom of server list to create a new server
4. Select a channel from the channels sidebar to view messages
5. Click **+** next to "TEXT CHANNELS" to create a new channel (requires permission)

### Chatting

- Type your message in the input box at the bottom
- Click **Send** or press Enter to send messages
- Messages appear in real-time for all users in the channel
- Use **:emoji_name:** syntax to insert custom emojis
- Click 📎 to attach images or files
- Click 😊 to view custom emojis

### Profile

- Click the 👤 icon to view your profile
- Upload a profile picture
- View your username and settings

### Logout

Click the **Logout** button in the top-right corner to sign out.

## API Endpoints

### Authentication

- **POST** `/api/register` - Create a new user account
  ```json
  {"username": "string", "password": "string"}
  ```
  Returns: `{success, username, token, user_id}`

- **POST** `/api/login` - Login to existing account  
  ```json
  {"username": "string", "password": "string"}
  ```
  Returns: `{success, username, token, user_id}`

- **POST** `/api/logout` - Logout current user
  - Requires: `Authorization: Bearer <token>`

### Servers

- **GET** `/api/servers` - Get all servers for current user
  - Returns: `{servers: [{id, name, description, owner_id, created_at}]}`

- **POST** `/api/servers` - Create a new server
  ```json
  {"name": "string", "description": "string"}
  ```
  - Returns: `{success, server: {...}}`

- **POST** `/api/servers/{id}/join` - Join a server
  - Returns: `{success}`

### Channels

- **GET** `/api/servers/{id}/channels` - Get all channels for a server
  - Requires: `view` permission
  - Returns: `{channels: [{id, server_id, name, description, type}]}`

- **POST** `/api/servers/{id}/channels` - Create a new channel
  ```json
  {"name": "string", "description": "string"}
  ```
  - Requires: `create_channel` permission
  - Returns: `{success, channel: {...}}`

- **DELETE** `/api/channels/{id}` - Delete a channel
  - Requires: `delete_channel` permission

### Messages

- **GET** `/api/servers/{server_id}/channels/{channel_id}/messages?since={id}` - Get messages
  - Requires: `view` permission
  - Returns: `{messages: [{id, user_id, username, content, attachments, created_at}]}`

- **POST** `/api/servers/{server_id}/channels/{channel_id}/messages` - Send message
  ```json
  {"content": "string", "attachments": [{path, filename}]}
  ```
  - Requires: `message` permission
  - Returns: `{success, message: {...}}`

### File Uploads

- **POST** `/api/upload/profile` - Upload profile picture
  - Content-Type: `multipart/form-data`
  - Field: `file`
  - Returns: `{success, path}`

- **POST** `/api/upload/attachment` - Upload message attachment
  - Content-Type: `multipart/form-data`
  - Field: `file`
  - Returns: `{success, path, filename}`

- **POST** `/api/servers/{id}/emojis` - Upload custom emoji
  - Content-Type: `multipart/form-data`
  - Fields: `file`, `name`
  - Requires: `manage` permission
  - Returns: `{success, name, path}`

### Emojis

- **GET** `/api/servers/{id}/emojis` - Get custom emojis for a server
  - Returns: `{emojis: [{id, server_id, name, image_path}]}`

## Permissions System

Each user can have the following permissions per server:

- **view** - View channels and read messages
- **message** - Send messages in channels
- **manage** - Manage server settings and add emojis
- **create_channel** - Create new channels
- **delete_channel** - Delete channels

Server owners automatically receive all permissions. Default members receive `view` and `message` permissions.

## Security Features

- ✅ Password hashing with SHA-256
- ✅ Token-based authentication
- ✅ Secure session management
- ✅ Permission-based access control
- ✅ Input validation and sanitization
- ✅ File upload restrictions
- ✅ Path traversal protection
- ✅ CORS enabled for development

## Technical Details

### Server (Python)

- Built with Python's built-in `http.server` module
- SQLite database for persistent storage
- File upload handling with multipart/form-data parsing
- Permission-based access control system
- Emoji processing with regex replacement
- Automatic file organization (profiles, attachments, emojis)

### Client (JavaScript)

- Vanilla JavaScript (no frameworks)
- RESTful API integration
- Automatic message polling (1 second interval)
- Local storage for session persistence
- File upload with preview
- Dynamic server/channel switching
- Real-time UI updates
- XSS protection with HTML escaping

### Database Schema

- **users** - User accounts with profile pictures
- **sessions** - Authentication tokens
- **servers** - Chat servers
- **server_members** - Server membership
- **channels** - Text channels within servers
- **messages** - Chat messages with attachments
- **permissions** - User permissions per server/channel
- **emojis** - Custom server emojis

## Customization

### Change Server Port

Edit [server/server.py](server/server.py):
```python
if __name__ == '__main__':
    run_server(host='0.0.0.0', port=8080)  # Change port here
```

### Adjust Polling Interval

Edit [client/app.js](client/app.js):
```javascript
const POLL_INTERVAL = 2000; // Change to 2 seconds
```

### Modify Theme Colors

Edit [client/style.css](client/style.css) CSS variables:
```css
:root {
    --primary-color: #5865F2;  /* Change primary color */
    --background: #36393f;      /* Change background */
    /* ... other colors ... */
}
```

## Limitations & Future Enhancements

### Current Limitations

- Poll-based messaging (not true real-time WebSocket)
- Basic authentication (no OAuth, 2FA)
- No encryption for messages in transit (use HTTPS in production)
- No message editing or deletion
- No user roles (only permission system)
- No private/direct messaging
- Limited file type validation

### Potential Enhancements

- [ ] Add database support (SQLite, PostgreSQL)
- [ ] Implement WebSocket for true real-time messaging
- [ ] Add private/direct messaging
- [ ] Create chat rooms/channels
- [ ] File and image sharing
- [ ] Message editing and deletion
- [ ] User profiles and avatars
- [ ] Typing indicators
- [ ] Read receipts
- [ ] Search functionality
- [ ] Message reactions/emojis
- [ ] Push notifications

## Project Structure Details

### Client Files

- **index.html** - Application structure with auth and chat screens
- **style.css** - Complete styling with Discord-inspired dark theme
- **app.js** - Client logic including:
  - Authentication flow
  - Message sending/receiving
  - User list management
  - Local storage handling

### Server Files

- **server.py** - Complete HTTP server implementation:
  - Request routing
  - Authentication handlers
  - Message management
  - Static file serving

### Common Files

- **constants.py** - Python constants for server
- **constants.js** - JavaScript constants for client

## Troubleshooting

### Server won't start

- Make sure Python 3.7+ is installed: `python3 --version`
- Check if port 8000 is available: `lsof -i :8000`
- Try a different port in server.py

### Can't connect to server

- Verify server is running
- Check firewall settings
- Ensure you're using `http://localhost:8000` not `https://`

### Messages not updating

- Check browser console for errors (F12)
- Verify authentication token is valid
- Refresh the page and login again

### Login/Register not working

- Check browser console for errors
- Verify server is running and accessible
- Clear browser cache and local storage

## Contributing

Feel free to fork this project and submit pull requests for any improvements!

## License

This project is open source and available for educational purposes.

---

**Made with ❤️ for instant messaging**