# Arcord Development Notes

## Development Setup

This file contains additional information for developers working on Arcord.

## Server Configuration

### Environment Variables

You can customize the server using environment variables:

```bash
export ARCORD_HOST="0.0.0.0"
export ARCORD_PORT="8000"
python3 server/server.py
```

### Data Storage

Currently using in-memory storage. To add persistent storage:

1. Install SQLite or another database
2. Create database schema
3. Replace in-memory dictionaries with database queries

Example schema:
```sql
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    message TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE sessions (
    token TEXT PRIMARY KEY,
    user_id INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);
```

## Client Development

### Development Server

For client-side development with hot reload, you can use:

```bash
# Python simple HTTP server
cd client
python3 -m http.server 8080
```

Then update `app.js` to point to the backend server:
```javascript
const API_BASE = 'http://localhost:8000';
```

### Build Process

Currently no build process is needed as we use vanilla JavaScript. To add modern features:

1. Install Node.js and npm
2. Set up a bundler (Webpack, Vite, etc.)
3. Add TypeScript for type safety
4. Use modern frameworks (React, Vue, etc.)

## Testing

### Manual Testing Checklist

- [ ] Register new user
- [ ] Login with existing user
- [ ] Send message
- [ ] Receive messages from other users
- [ ] View users list
- [ ] Logout
- [ ] Session persistence (refresh page)

### API Testing

Use curl to test API endpoints:

```bash
# Register
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass123"}'

# Login
curl -X POST http://localhost:8000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"testpass123"}'

# Send message (replace TOKEN with actual token)
curl -X POST http://localhost:8000/api/message \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer TOKEN" \
  -d '{"message":"Hello World"}'

# Get messages
curl http://localhost:8000/api/messages?since=0 \
  -H "Authorization: Bearer TOKEN"
```

## Performance Considerations

### Current Limitations

- Single-threaded server
- In-memory storage (limited by RAM)
- Poll-based messaging (network overhead)

### Optimization Ideas

1. **Use WebSockets** - Replace polling with WebSocket connections
2. **Add caching** - Cache user data and recent messages
3. **Database indexing** - Index frequently queried fields
4. **Message pagination** - Limit messages loaded per request
5. **CDN for static files** - Serve client files from CDN
6. **Load balancing** - Distribute across multiple servers
7. **Rate limiting** - Prevent spam and abuse

## Security Enhancements

### Recommendations

1. **HTTPS** - Use TLS/SSL in production
2. **Better password hashing** - Use bcrypt, scrypt, or Argon2
3. **Session expiry** - Implement token expiration
4. **CSRF protection** - Add CSRF tokens to requests
5. **Input validation** - Stricter validation on all inputs
6. **SQL injection prevention** - Use parameterized queries (when adding DB)
7. **XSS prevention** - Already implemented HTML escaping
8. **Rate limiting** - Limit login attempts and message frequency

## Deployment

### Production Checklist

- [ ] Use production WSGI server (gunicorn, uWSGI)
- [ ] Set up reverse proxy (nginx, Apache)
- [ ] Enable HTTPS with SSL certificate
- [ ] Use proper database (PostgreSQL, MySQL)
- [ ] Set up logging and monitoring
- [ ] Configure backups
- [ ] Set up error tracking (Sentry, etc.)
- [ ] Add rate limiting
- [ ] Configure CORS properly
- [ ] Minify client-side files
- [ ] Set up CI/CD pipeline

### Example nginx configuration

```nginx
server {
    listen 80;
    server_name arcord.example.com;
    
    location / {
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
    
    location /client {
        alias /path/to/Arcord/client;
    }
}
```

## Contributing Guidelines

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

### Code Style

- Python: Follow PEP 8
- JavaScript: Use consistent indentation (2 or 4 spaces)
- Add comments for complex logic
- Keep functions small and focused

## Resources

- [Python http.server docs](https://docs.python.org/3/library/http.server.html)
- [MDN Web Docs](https://developer.mozilla.org/)
- [WebSocket API](https://developer.mozilla.org/en-US/docs/Web/API/WebSockets_API)
- [OWASP Security Guidelines](https://owasp.org/)
