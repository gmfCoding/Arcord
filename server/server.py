#!/usr/bin/env python3
"""
Arcord Chat Server v2.0
Enhanced with servers, channels, permissions, and file uploads
"""

from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import os
import cgi
import io
from datetime import datetime
from urllib.parse import parse_qs, urlparse
import mimetypes
import base64
import uuid

from database import Database, init_database, get_db

# Initialize database on startup
if not os.path.exists(os.path.join(os.path.dirname(__file__), 'arcord.db')):
    init_database()

# Upload directories
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), 'uploads')
PROFILE_PICS_DIR = os.path.join(UPLOAD_DIR, 'profile_pictures')
ATTACHMENTS_DIR = os.path.join(UPLOAD_DIR, 'attachments')
EMOJIS_DIR = os.path.join(UPLOAD_DIR, 'emojis')

# Ensure upload directories exist
for directory in [UPLOAD_DIR, PROFILE_PICS_DIR, ATTACHMENTS_DIR, EMOJIS_DIR]:
    os.makedirs(directory, exist_ok=True)


class ChatHandler(BaseHTTPRequestHandler):
    """HTTP Request Handler for the enhanced chat server"""
    
    def _set_headers(self, status=200, content_type='application/json'):
        """Set response headers"""
        self.send_response(status)
        self.send_header('Content-type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS')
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
        """Verify token and return user_id"""
        token = self._get_token()
        if token:
            user_id = Database.get_user_by_token(token)
            return user_id
        return None
    
    def do_OPTIONS(self):
        """Handle OPTIONS requests for CORS"""
        self._set_headers()
    
    def do_GET(self):
        """Handle GET requests"""
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        
        # API routes
        if path == '/api/servers':
            self._handle_get_servers()
        
        elif path.startswith('/api/servers/') and '/channels' in path:
            if path.endswith('/channels'):
                self._handle_get_channels(path)
            else:
                self._handle_get_channel_messages(path, parsed_path)
        
        elif path == '/api/users':
            self._handle_get_users()
        
        elif path.startswith('/api/users/search'):
            self._handle_search_users(parsed_path)
        
        elif path == '/api/dms':
            self._handle_get_dm_conversations()
        
        elif path.startswith('/api/dms/') and path.endswith('/messages'):
            self._handle_get_dm_messages(path, parsed_path)
        
        elif path.startswith('/api/servers/') and '/emojis' in path:
            self._handle_get_emojis(path)
        
        elif path.startswith('/uploads/'):
            self._serve_upload(path)
        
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
        
        elif path == '/api/servers':
            self._handle_create_server()
        
        elif path == '/api/servers/join':
            self._handle_join_server_by_code()
        
        elif path.startswith('/api/servers/') and path.endswith('/join'):
            self._handle_join_server(path)
        
        elif path.startswith('/api/servers/') and '/channels/' in path and path.endswith('/messages'):
            self._handle_send_message(path)
        
        elif path.startswith('/api/dms/') and path.endswith('/messages'):
            self._handle_send_dm(path)
        
        elif path.startswith('/api/servers/') and path.endswith('/channels'):
            self._handle_create_channel(path)
        
        elif path == '/api/upload/profile':
            self._handle_upload_profile_picture()
        
        elif path == '/api/upload/attachment':
            self._handle_upload_attachment()
        
        elif path.startswith('/api/servers/') and '/emojis' in path:
            self._handle_upload_emoji(path)
        
        else:
            self._send_json({'error': 'Not found'}, 404)
    
    def do_DELETE(self):
        """Handle DELETE requests"""
        path = self.path
        
        if path.startswith('/api/channels/'):
            self._handle_delete_channel(path)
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
            content_type, _ = mimetypes.guess_type(file_path)
            if not content_type:
                if path.endswith('.js'):
                    content_type = 'application/javascript'
                elif path.endswith('.css'):
                    content_type = 'text/css'
                elif path.endswith('.html'):
                    content_type = 'text/html'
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
    
    def _serve_upload(self, path):
        """Serve uploaded files"""
        file_path = os.path.join(os.path.dirname(__file__), path.lstrip('/'))
        
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            
            content_type, _ = mimetypes.guess_type(file_path)
            if not content_type:
                content_type = 'application/octet-stream'
            
            self._set_headers(200, content_type)
            self.wfile.write(content)
        except FileNotFoundError:
            self._send_json({'error': 'File not found'}, 404)
    
    # ===== Authentication Handlers =====
    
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
            
            if Database.get_user_by_username(username):
                self._send_json({'error': 'Username already exists'}, 400)
                return
            
            # Create user
            user_id = Database.create_user(username, password)
            token = Database.create_session(user_id)
            
            # Create default server for user
            server_id = Database.create_server(f"{username}'s Server", user_id, "Your personal server")
            
            self._send_json({
                'success': True,
                'username': username,
                'token': token,
                'user_id': user_id
            })
            print(f"New user registered: {username}")
        
        except Exception as e:
            print(f"Register error: {e}")
            self._send_json({'error': 'Registration failed'}, 500)
    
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
            
            user_id = Database.authenticate_user(username, password)
            
            if not user_id:
                self._send_json({'error': 'Invalid credentials'}, 401)
                return
            
            token = Database.create_session(user_id)
            
            self._send_json({
                'success': True,
                'username': username,
                'token': token,
                'user_id': user_id
            })
            print(f"User logged in: {username}")
        
        except Exception as e:
            print(f"Login error: {e}")
            self._send_json({'error': 'Login failed'}, 500)
    
    def _handle_logout(self):
        """Handle user logout"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        token = self._get_token()
        Database.delete_session(token)
        
        self._send_json({'success': True})
        user = Database.get_user_by_id(user_id)
        print(f"User logged out: {user['username']}")
    
    # ===== Server Handlers =====
    
    def _handle_get_servers(self):
        """Get all servers for the current user"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        servers = Database.get_user_servers(user_id)
        self._send_json({
            'servers': [dict(s) for s in servers]
        })
    
    def _handle_create_server(self):
        """Create a new server"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            body = self._get_body()
            data = json.loads(body)
            
            name = data.get('name', '').strip()
            description = data.get('description', '')
            password = data.get('password', '')
            
            if not name:
                self._send_json({'error': 'Server name required'}, 400)
                return
            
            server_id = Database.create_server(name, user_id, description, password if password else None)
            server = Database.get_server(server_id)
            
            self._send_json({
                'success': True,
                'server': dict(server)
            })
            print(f"Server created: {name}")
        
        except Exception as e:
            print(f"Create server error: {e}")
            import traceback
            traceback.print_exc()
            self._send_json({'error': 'Failed to create server'}, 500)
    
    def _handle_join_server(self, path):
        """Join a server by ID"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            server_id = int(path.split('/')[3])
            
            body = self._get_body()
            data = json.loads(body) if body else {}
            password = data.get('password', None)
            
            success = Database.join_server(server_id, user_id, password)
            
            if not success:
                self._send_json({'error': 'Incorrect password'}, 403)
                return
            
            self._send_json({'success': True})
            print(f"User {user_id} joined server {server_id}")
        
        except Exception as e:
            print(f"Join server error: {e}")
            import traceback
            traceback.print_exc()
            self._send_json({'error': 'Failed to join server'}, 500)
    
    def _handle_join_server_by_code(self):
        """Join a server by invite code"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            body = self._get_body()
            data = json.loads(body)
            
            invite_code = data.get('invite_code', '').strip().upper()
            password = data.get('password', None)
            
            if not invite_code:
                self._send_json({'error': 'Invite code required'}, 400)
                return
            
            server_id, error = Database.join_server_by_code(invite_code, user_id, password)
            
            if error:
                self._send_json({'error': error}, 403 if 'password' in error.lower() else 404)
                return
            
            server = Database.get_server(server_id)
            self._send_json({
                'success': True,
                'server': dict(server)
            })
            print(f"User {user_id} joined server {server_id} via invite code")
        
        except Exception as e:
            print(f"Join server by code error: {e}")
            import traceback
            traceback.print_exc()
            self._send_json({'error': 'Failed to join server'}, 500)
    
    # ===== Channel Handlers =====
    
    def _handle_get_channels(self, path):
        """Get all channels for a server"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            server_id = int(path.split('/')[3])
            
            # Check if user has view permission
            if not Database.has_permission(user_id, server_id, 'view'):
                self._send_json({'error': 'No permission to view channels'}, 403)
                return
            
            channels = Database.get_server_channels(server_id)
            self._send_json({
                'channels': [dict(c) for c in channels]
            })
        
        except Exception as e:
            print(f"Get channels error: {e}")
            self._send_json({'error': 'Failed to get channels'}, 500)
    
    def _handle_create_channel(self, path):
        """Create a new channel"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            server_id = int(path.split('/')[3])
            
            # Check if user has create_channel permission
            if not Database.has_permission(user_id, server_id, 'create_channel'):
                self._send_json({'error': 'No permission to create channels'}, 403)
                return
            
            body = self._get_body()
            data = json.loads(body)
            
            name = data.get('name', '').strip()
            description = data.get('description', '')
            
            if not name:
                self._send_json({'error': 'Channel name required'}, 400)
                return
            
            channel_id = Database.create_channel(server_id, name, description)
            channel = Database.get_channel(channel_id)
            
            self._send_json({
                'success': True,
                'channel': dict(channel)
            })
            print(f"Channel created: {name} in server {server_id}")
        
        except Exception as e:
            print(f"Create channel error: {e}")
            self._send_json({'error': 'Failed to create channel'}, 500)
    
    def _handle_delete_channel(self, path):
        """Delete a channel"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            channel_id = int(path.split('/')[3])
            channel = Database.get_channel(channel_id)
            
            if not channel:
                self._send_json({'error': 'Channel not found'}, 404)
                return
            
            server_id = channel['server_id']
            
            # Check if user has delete_channel permission
            if not Database.has_permission(user_id, server_id, 'delete_channel'):
                self._send_json({'error': 'No permission to delete channels'}, 403)
                return
            
            Database.delete_channel(channel_id)
            
            self._send_json({'success': True})
            print(f"Channel {channel_id} deleted")
        
        except Exception as e:
            print(f"Delete channel error: {e}")
            self._send_json({'error': 'Failed to delete channel'}, 500)
    
    # ===== Message Handlers =====
    
    def _handle_get_channel_messages(self, path, parsed_path):
        """Get messages from a channel"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            parts = path.split('/')
            channel_id = int(parts[5])
            
            channel = Database.get_channel(channel_id)
            
            if not channel:
                self._send_json({'error': 'Channel not found'}, 404)
                return
            
            server_id = channel['server_id']
            
            # Check view permission
            if not Database.has_permission(user_id, server_id, 'view'):
                self._send_json({'error': 'No permission to view messages'}, 403)
                return
            
            params = parse_qs(parsed_path.query)
            since_id = int(params.get('since', [0])[0])
            
            messages = Database.get_messages(channel_id, since_id)
            
            self._send_json({'messages': messages})
        
        except Exception as e:
            print(f"Get messages error: {e}")
            self._send_json({'error': 'Failed to get messages'}, 500)
    
    def _handle_send_message(self, path):
        """Send a message to a channel"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            parts = path.split('/')
            channel_id = int(parts[5])
            
            channel = Database.get_channel(channel_id)
            if not channel:
                self._send_json({'error': 'Channel not found'}, 404)
                return
            
            server_id = channel['server_id']
            
            # Check message permission
            if not Database.has_permission(user_id, server_id, 'message'):
                self._send_json({'error': 'No permission to send messages'}, 403)
                return
            
            body = self._get_body()
            data = json.loads(body)
            
            content = data.get('content', '').strip()
            attachments = data.get('attachments', [])
            
            if not content and not attachments:
                self._send_json({'error': 'Message cannot be empty'}, 400)
                return
            
            # Process emoji replacements: :emoji_name: -> <img>
            content = self._process_emojis(content, server_id)
            
            message_id = Database.create_message(user_id, channel_id, content, attachments)
            
            # Get the created message with user info
            messages = Database.get_messages(channel_id, message_id - 1, 1)
            message = messages[0] if messages else None
            
            self._send_json({
                'success': True,
                'message': message
            })
            
            user = Database.get_user_by_id(user_id)
            print(f"Message from {user['username']} in channel {channel_id}")
        
        except Exception as e:
            print(f"Send message error: {e}")
            self._send_json({'error': 'Failed to send message'}, 500)
    
    def _process_emojis(self, content, server_id):
        """Replace :emoji_name: with emoji images"""
        import re
        
        # Get server emojis
        emojis = Database.get_server_emojis(server_id)
        emoji_map = {emoji['name']: emoji['image_path'] for emoji in emojis}
        
        # Replace :emoji_name: with <img> tags
        def replace_emoji(match):
            emoji_name = match.group(1)
            if emoji_name in emoji_map:
                return f'<img class="emoji" src="/uploads/emojis/{os.path.basename(emoji_map[emoji_name])}" alt=":{emoji_name}:" title=":{emoji_name}:">'
            return match.group(0)
        
        return re.sub(r':([a-zA-Z0-9_]+):', replace_emoji, content)
    
    # ===== File Upload Handlers =====
    
    def _handle_upload_profile_picture(self):
        """Handle profile picture upload"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            # Parse multipart form data
            content_type = self.headers['Content-Type']
            if 'multipart/form-data' not in content_type:
                self._send_json({'error': 'Invalid content type'}, 400)
                return
            
            # Get form data
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST'}
            )
            
            if 'file' not in form:
                self._send_json({'error': 'No file provided'}, 400)
                return
            
            file_item = form['file']
            if not file_item.file:
                self._send_json({'error': 'Invalid file'}, 400)
                return
            
            # Generate unique filename
            ext = os.path.splitext(file_item.filename)[1]
            filename = f"{user_id}_{uuid.uuid4().hex}{ext}"
            file_path = os.path.join(PROFILE_PICS_DIR, filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_item.file.read())
            
            # Update database
            relative_path = f"/uploads/profile_pictures/{filename}"
            Database.update_profile_picture(user_id, relative_path)
            
            self._send_json({
                'success': True,
                'path': relative_path
            })
            print(f"Profile picture uploaded for user {user_id}")
        
        except Exception as e:
            print(f"Upload profile picture error: {e}")
            self._send_json({'error': 'Failed to upload'}, 500)
    
    def _handle_upload_attachment(self):
        """Handle message attachment upload"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            # Parse multipart form data
            content_type = self.headers['Content-Type']
            if 'multipart/form-data' not in content_type:
                self._send_json({'error': 'Invalid content type'}, 400)
                return
            
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST'}
            )
            
            if 'file' not in form:
                self._send_json({'error': 'No file provided'}, 400)
                return
            
            file_item = form['file']
            if not file_item.file:
                self._send_json({'error': 'Invalid file'}, 400)
                return
            
            # Generate unique filename
            ext = os.path.splitext(file_item.filename)[1]
            filename = f"{uuid.uuid4().hex}{ext}"
            file_path = os.path.join(ATTACHMENTS_DIR, filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_item.file.read())
            
            relative_path = f"/uploads/attachments/{filename}"
            
            self._send_json({
                'success': True,
                'path': relative_path,
                'filename': file_item.filename
            })
            print(f"Attachment uploaded: {filename}")
        
        except Exception as e:
            print(f"Upload attachment error: {e}")
            self._send_json({'error': 'Failed to upload'}, 500)
    
    def _handle_upload_emoji(self, path):
        """Handle custom emoji upload"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            server_id = int(path.split('/')[3])
            
            # Check manage permission
            if not Database.has_permission(user_id, server_id, 'manage'):
                self._send_json({'error': 'No permission to add emojis'}, 403)
                return
            
            # Parse multipart form data
            content_type = self.headers['Content-Type']
            if 'multipart/form-data' not in content_type:
                self._send_json({'error': 'Invalid content type'}, 400)
                return
            
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={'REQUEST_METHOD': 'POST'}
            )
            
            if 'file' not in form or 'name' not in form:
                self._send_json({'error': 'File and name required'}, 400)
                return
            
            file_item = form['file']
            emoji_name = form['name'].value
            
            if not file_item.file or not emoji_name:
                self._send_json({'error': 'Invalid data'}, 400)
                return
            
            # Generate unique filename
            ext = os.path.splitext(file_item.filename)[1]
            filename = f"{server_id}_{emoji_name}_{uuid.uuid4().hex}{ext}"
            file_path = os.path.join(EMOJIS_DIR, filename)
            
            # Save file
            with open(file_path, 'wb') as f:
                f.write(file_item.file.read())
            
            # Add to database
            Database.create_emoji(server_id, emoji_name, file_path, user_id)
            
            self._send_json({
                'success': True,
                'name': emoji_name,
                'path': f"/uploads/emojis/{filename}"
            })
            print(f"Emoji uploaded: {emoji_name} for server {server_id}")
        
        except Exception as e:
            print(f"Upload emoji error: {e}")
            self._send_json({'error': 'Failed to upload emoji'}, 500)
    
    def _handle_get_emojis(self, path):
        """Get custom emojis for a server"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            server_id = int(path.split('/')[3])
            emojis = Database.get_server_emojis(server_id)
            
            self._send_json({
                'emojis': [dict(e) for e in emojis]
            })
        
        except Exception as e:
            print(f"Get emojis error: {e}")
            self._send_json({'error': 'Failed to get emojis'}, 500)
    
    def _handle_get_users(self):
        """Get list of users (legacy)"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        # Return empty for now - could show server members instead
        self._send_json({'users': []})
    
    # ===== Direct Message Handlers =====
    
    def _handle_search_users(self, parsed_path):
        """Search for users by username"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            query_params = parse_qs(parsed_path.query)
            query = query_params.get('q', [''])[0]
            
            if not query or len(query) < 2:
                self._send_json({'users': []})
                return
            
            users = Database.search_users(query, exclude_user_id=user_id)
            self._send_json({
                'users': [dict(u) for u in users]
            })
        except Exception as e:
            print(f"Search users error: {e}")
            self._send_json({'error': 'Failed to search users'}, 500)
    
    def _handle_get_dm_conversations(self):
        """Get list of DM conversations for current user"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            conversations = Database.get_dm_conversations(user_id)
            self._send_json({
                'conversations': [dict(c) for c in conversations]
            })
        except Exception as e:
            print(f"Get DM conversations error: {e}")
            self._send_json({'error': 'Failed to get conversations'}, 500)
    
    def _handle_get_dm_messages(self, path, parsed_path):
        """Get direct messages with a specific user"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            # Extract other_user_id from path: /api/dms/{user_id}/messages
            parts = path.split('/')
            other_user_id = int(parts[3])
            
            query_params = parse_qs(parsed_path.query)
            since_id = int(query_params.get('since', ['0'])[0])
            
            messages = Database.get_direct_messages(user_id, other_user_id, since_id)
            
            # Mark messages as read
            Database.mark_dms_as_read(user_id, other_user_id)
            
            self._send_json({'messages': messages})
        except Exception as e:
            print(f"Get DM messages error: {e}")
            import traceback
            traceback.print_exc()
            self._send_json({'error': 'Failed to get messages'}, 500)
    
    def _handle_send_dm(self, path):
        """Send a direct message to a user"""
        user_id = self._verify_token()
        if not user_id:
            self._send_json({'error': 'Unauthorized'}, 401)
            return
        
        try:
            # Extract receiver_id from path: /api/dms/{user_id}/messages
            parts = path.split('/')
            receiver_id = int(parts[3])
            
            body = self._get_body()
            data = json.loads(body)
            
            content = data.get('content', '').strip()
            attachments = data.get('attachments', [])
            
            if not content and not attachments:
                self._send_json({'error': 'Message content required'}, 400)
                return
            
            message_id = Database.send_direct_message(sender_id=user_id, receiver_id=receiver_id, 
                                                     content=content, attachments=attachments)
            
            self._send_json({
                'success': True,
                'message_id': message_id
            })
            print(f"DM sent from user {user_id} to user {receiver_id}")
        except Exception as e:
            print(f"Send DM error: {e}")
            import traceback
            traceback.print_exc()
            self._send_json({'error': 'Failed to send message'}, 500)
    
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
║      Arcord Chat Server v2.0 Started      ║
╠═══════════════════════════════════════════╣
║  Server running on http://{host}:{port}  ║
║  Enhanced with:                           ║
║    • Multiple servers & channels          ║
║    • Permissions system                   ║
║    • File uploads                         ║
║    • Custom emojis                        ║
║    • SQLite database                      ║
║                                           ║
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
