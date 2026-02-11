#!/usr/bin/env python3
"""
Arcord Chat Server
A simple HTTP server for instant messaging with authentication
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import hashlib
import secrets
import threading
from datetime import datetime
from urllib.parse import parse_qs, urlparse
import os

# In-memory data storage
users_db = {}  # {username: {password_hash, token, created_at}}
sessions = {}  # {token: username}
messages = []  # [{id, username, message, timestamp}]
message_lock = threading.Lock()
message_id_counter = 0


def hash_password(password):
    """Hash password using SHA256"""
    return hashlib.sha256(password.encode()).hexdigest()


def generate_token():
    """Generate a secure random token"""
    return secrets.token_hex(32)


class ChatHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler for the chat server"""
    
    def _set_headers(self, status=200, content_type='application/json'):
        """Set response headers"""
        self.send_response(status)
        self.send_header('Content-type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.end_headers()
    
    def _send_json(self, data, status=200):
        """Send JSON response"""
        self._set_headers(status)
        self.wfile.write(json.dumps(data).encode())
    
    def _get_body(self):
        """Get request body"""
        content_length = int(self.headers.get('Content-Length', 0))
        return self.rfile.read(content_length).decode()
    
    def _get_token(self):
        """Extract token from Authorization header"""
        auth_header = self.headers.get('Authorization', '')
        if auth_header.startswith('Bearer '):
            return auth_header[7:]
        return None
    
    def _verify_token(self):
        """Verify token and return username"""
        token = self._get_token()
        if token and token in sessions:
            return sessions[token]
        return None
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests for CORS"""
        self._set_headers()
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # API routes
        if path == '/api/messages':
            self._handle_get_messages()
        
        elif path == '/api/users':
            self._handle_get_users()
        
        # Serve static files (everything else)
        else:
            self._serve_static_file(path)
    
    def do_POST(self):
        """Handle POST requests"""
        path = self.path
        
        if path == '/api/register':
            self._handle_register()
        
        elif path == '/api/login':
            self._handle_login()
        
        elif path == '/api/logout':
            self._handle_logout()
        
        elif path == '/api/message':
            self._handle_send_message()
        
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def _serve_static_file(self, path):
        """Serve static files from client directory"""
        # Normalize path
        if path == '/':
            path = '/index.html'
        elif path.startswith('/client'):
            path = path[7:]  # Remove /client prefix
        
        # Build absolute file path
        client_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'client')
        client_dir = os.path.abspath(client_dir)
        file_path = os.path.join(client_dir, path.lstrip('/'))
        file_path = os.path.abspath(file_path)
        
        # Security check: ensure file is within client directory
        if not file_path.startswith(client_dir):
            self._set_headers(404, 'text/html')
            self.wfile.write(b'<h1>404 Not Found</h1>')
            return
        
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
                
            # Determine content type
            if path.endswith('.html'):
                content_type = 'text/html'
            elif path.endswith('.css'):
                content_type = 'text/css'
            elif path.endswith('.js'):
                content_type = 'application/javascript'
            elif path.endswith('.json'):
                content_type = 'application/json'
            elif path.endswith('.png'):
                content_type = 'image/png'
            elif path.endswith('.jpg') or path.endswith('.jpeg'):
                content_type = 'image/jpeg'
            elif path.endswith('.svg'):
                content_type = 'image/svg+xml'
            else:
                content_type = 'application/octet-stream'
            
            self._set_headers(200, content_type)
            self.wfile.write(content)
        
        except FileNotFoundError:
            self._set_headers(404, 'text/html')
            self.wfile.write(b'<h1>404 Not Found</h1>')
        except Exception as e:
            self._set_headers(500, 'text/html')
            self.wfile.write(b'<h1>500 Internal Server Error</h1>')
    
    def _handle_register(self):
        """Handle user registration"""
        try:
            body = self._get_body()
            data = json.loads(body)
            
            username = data.get('username', '').strip()
            password = data.get('password', '')
            
            # Validation
            if not username or not password:
                self._send_json({'error': 'Username and password required'}, 400)
                return
            
            if len(username) < 3:
                self._send_json({'error': 'Username must be at least 3 characters'}, 400)
                return
            
            if len(password) < 6:
                self._send_json({'error': 'Password must be at least 6 characters'}, 400)
                return
            
            if username in users_db:
                self._send_json({'error': 'Username already exists'}, 400)
                return
            
            # Create user
            password_hash = hash_password(password)
            token = generate_token()
            
            users_db[username] = {
                'password_hash': password_hash,
                'created_at': datetime.now().isoformat()
            }
            
            sessions[token] = username
            
            self._send_json({
                'success': True,
                'username': username,
                'token': token
            })
            print(f"New user registered: {username}")
        
        except json.JSONDecodeError:
            self._send_json({'error': 'Invalid JSON'}, 400)
    
    def _handle_login(self):
        """Handle user login"""
        try:
            body = self._get_body()
            data = json.loads(body)
            
            username = data.get('username', '').strip()
            password = data.get('password', '')
            
            if not username or not password:
                self._send_json({'error': 'Username and password required'}, 400)
                return
            
            if username not in users_db:
                self._send_json({'error': 'Invalid credentials'}, 401)
                return
            
            password_hash = hash_password(password)
            if users_db[username]['password_hash'] != password_hash:
                self._send_json({'error': 'Invalid credentials'}, 401)
                return
            
            # Generate new token
            token = generate_token()
            sessions[token] = username
            
            self._send_json({
                'success': True,
                'username': username,
                'token': token
            })
            print(f"User logged in: {username}")
        
        except json.JSONDecodeError:
            self._send_json({'error': 'Invalid JSON'}, 400)
    
    def _handle_logout(self):
        """Handle user logout"""
        username = self._verify_token()
        if not username:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        token = self._get_token()
        if token in sessions:
            del sessions[token]
        
        self._send_json({'success': True})
        print(f"User logged out: {username}")
    
    def _handle_send_message(self):
        """Handle sending a message"""
        username = self._verify_token()
        if not username:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            body = self._get_body()
            data = json.loads(body)
            
            message_text = data.get('message', '').strip()
            
            if not message_text:
                self._send_json({'error': 'Message cannot be empty'}, 400)
                return
            
            # Add message
            global message_id_counter
            with message_lock:
                message_id_counter += 1
                message = {
                    'id': message_id_counter,
                    'username': username,
                    'message': message_text,
                    'timestamp': datetime.now().isoformat()
                }
                messages.append(message)
                
                # Keep only last 1000 messages
                if len(messages) > 1000:
                    messages.pop(0)
            
            self._send_json({
                'success': True,
                'message': message
            })
            print(f"Message from {username}: {message_text}")
        
        except json.JSONDecodeError:
            self._send_json({'error': 'Invalid JSON'}, 400)
    
    def _handle_get_messages(self):
        """Handle getting messages"""
        username = self._verify_token()
        if not username:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        # Get query parameters
        parsed_path = urlparse(self.path)
        params = parse_qs(parsed_path.query)
        
        since_id = int(params.get('since', [0])[0])
        
        # Get messages since the specified ID
        with message_lock:
            new_messages = [msg for msg in messages if msg['id'] > since_id]
        
        self._send_json({
            'messages': new_messages
        })
    
    def _handle_get_users(self):
        """Handle getting list of users"""
        username = self._verify_token()
        if not username:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        # Return list of usernames (without sensitive data)
        user_list = list(users_db.keys())
        
        self._send_json({
            'users': user_list
        })
    
    def log_message(self, format, *args):
        """Override to customize logging"""
        # Only log errors
        if args[1][0] in ['4', '5']:
            super().log_message(format, *args)


def run_server(host='0.0.0.0', port=8000):
    """Start the HTTP server"""
    server_address = (host, port)
    httpd = HTTPServer(server_address, ChatHandler)
    
    print(f"""
╔═══════════════════════════════════════════╗
║        Arcord Chat Server Started         ║
╠═══════════════════════════════════════════╣
║  Server running on http://{host}:{port}  ║
║  Press Ctrl+C to stop the server          ║
╚═══════════════════════════════════════════╝
    """)
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.shutdown()


if __name__ == '__main__':
    run_server()
