# Arcord - Instant Messaging Web App

🗨️ A real-time chat application with client-server architecture, built with Python and vanilla JavaScript.

## Features

- 🔐 **User Authentication** - Register and login with secure password hashing
- 💬 **Instant Messaging** - Real-time chat with automatic message polling
- 👥 **User Management** - View online users
- 🎨 **Modern UI** - Discord-inspired dark theme interface
- 📱 **Responsive Design** - Works on desktop and mobile devices

## Architecture

The project is organized into three main components:

```
Arcord/
├── client/           # Frontend web application
│   ├── index.html    # Main HTML structure
│   ├── style.css     # UI styling (Discord-like theme)
│   └── app.js        # Client-side logic and API calls
├── server/           # Backend Python server
│   └── server.py     # HTTP server with authentication and chat API
└── common/           # Shared utilities and constants
    ├── constants.py  # Python constants
    └── constants.js  # JavaScript constants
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

### Chatting

- Type your message in the input box at the bottom
- Click **Send** or press Enter to send
- Messages appear in real-time for all connected users
- Click the 👥 icon to view the users list

### Logout

Click the **Logout** button in the top-right corner to sign out.

## API Endpoints

### Authentication

- **POST** `/api/register` - Create a new user account
  ```json
  {
    "username": "string",
    "password": "string"
  }
  ```

- **POST** `/api/login` - Login to existing account
  ```json
  {
    "username": "string",
    "password": "string"
  }
  ```

- **POST** `/api/logout` - Logout current user
  - Requires: `Authorization: Bearer <token>` header

### Messaging

- **POST** `/api/message` - Send a new message
  ```json
  {
    "message": "string"
  }
  ```
  - Requires: `Authorization: Bearer <token>` header

- **GET** `/api/messages?since=<id>` - Get messages since ID
  - Requires: `Authorization: Bearer <token>` header
  - Returns: Array of messages

- **GET** `/api/users` - Get list of registered users
  - Requires: `Authorization: Bearer <token>` header
  - Returns: Array of usernames

## Security Features

- ✅ Password hashing with SHA-256
- ✅ Token-based authentication
- ✅ Secure session management
- ✅ Input validation and sanitization
- ✅ CORS enabled for development

## Technical Details

### Server (Python)

- Built with Python's built-in `http.server` module
- In-memory data storage (users, sessions, messages)
- Thread-safe message handling
- Automatic message history limiting (1000 messages max)

### Client (JavaScript)

- Vanilla JavaScript (no frameworks)
- RESTful API integration
- Automatic message polling (1 second interval)
- Local storage for session persistence
- XSS protection with HTML escaping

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

- In-memory storage (data lost on server restart)
- No persistent user sessions across server restarts
- Basic authentication (no OAuth, 2FA)
- No encryption for messages in transit (use HTTPS in production)
- No file/image sharing
- Limited to 1000 messages in history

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