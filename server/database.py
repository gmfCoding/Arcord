"""
Database layer for Arcord using SQLite
"""

import sqlite3
import hashlib
import secrets
from datetime import datetime
import os
import json
from contextlib import contextmanager

DATABASE_PATH = os.path.join(os.path.dirname(__file__), 'arcord.db')


@contextmanager
def get_db():
    """Context manager for database connections"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def init_database():
    """Initialize database with schema"""
    with get_db() as conn:
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                profile_picture TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Sessions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Servers table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS servers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                description TEXT,
                icon TEXT,
                owner_id INTEGER NOT NULL,
                invite_code TEXT UNIQUE,
                password_hash TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (owner_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Add columns if they don't exist (for existing databases)
        try:
            cursor.execute("ALTER TABLE servers ADD COLUMN invite_code TEXT")
        except:
            pass
        try:
            cursor.execute("ALTER TABLE servers ADD COLUMN password_hash TEXT")
        except:
            pass
        
        # Generate invite codes for servers that don't have them
        try:
            cursor.execute("SELECT id FROM servers WHERE invite_code IS NULL")
            servers_without_codes = cursor.fetchall()
            
            import string
            for server in servers_without_codes:
                # Generate unique invite code
                while True:
                    chars = string.ascii_uppercase + string.digits
                    invite_code = ''.join(secrets.choice(chars) for _ in range(8))
                    # Check if code already exists
                    cursor.execute('SELECT id FROM servers WHERE invite_code = ?', (invite_code,))
                    if not cursor.fetchone():
                        cursor.execute("UPDATE servers SET invite_code = ? WHERE id = ?", (invite_code, server['id']))
                        break
            
            if servers_without_codes:
                print(f"Generated invite codes for {len(servers_without_codes)} existing server(s)")
        except sqlite3.OperationalError:
            # Column doesn't exist yet (fresh database), skip
            pass
        
        # Server members table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS server_members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(server_id, user_id),
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Channels table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                description TEXT,
                type TEXT DEFAULT 'text',
                position INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE
            )
        ''')
        
        # Permissions table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS permissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                server_id INTEGER NOT NULL,
                channel_id INTEGER,
                permission_type TEXT NOT NULL,
                granted BOOLEAN DEFAULT 1,
                UNIQUE(user_id, server_id, channel_id, permission_type),
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE,
                FOREIGN KEY (channel_id) REFERENCES channels(id) ON DELETE CASCADE
            )
        ''')
        
        # Messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                channel_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                attachments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                edited_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (channel_id) REFERENCES channels(id) ON DELETE CASCADE
            )
        ''')
        
        # Emojis table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS emojis (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                server_id INTEGER,
                name TEXT NOT NULL,
                image_path TEXT NOT NULL,
                created_by INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (server_id) REFERENCES servers(id) ON DELETE CASCADE,
                FOREIGN KEY (created_by) REFERENCES users(id)
            )
        ''')
        
        # Direct messages table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS direct_messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL,
                receiver_id INTEGER NOT NULL,
                content TEXT NOT NULL,
                attachments TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                edited_at TIMESTAMP,
                read BOOLEAN DEFAULT 0,
                FOREIGN KEY (sender_id) REFERENCES users(id) ON DELETE CASCADE,
                FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
            )
        ''')
        
        # Create indexes
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_server_members_server_id ON server_members(server_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_server_members_user_id ON server_members(user_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_channels_server_id ON channels(server_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_channel_id ON messages(channel_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_messages_created_at ON messages(created_at)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_permissions_user_server ON permissions(user_id, server_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_emojis_server_id ON emojis(server_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_direct_messages_sender ON direct_messages(sender_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_direct_messages_receiver ON direct_messages(receiver_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_direct_messages_created_at ON direct_messages(created_at)')
        
        print("Database initialized successfully")


class Database:
    """Database operations wrapper"""
    
    @staticmethod
    def hash_password(password):
        """Hash password using SHA256"""
        return hashlib.sha256(password.encode()).hexdigest()
    
    @staticmethod
    def generate_token():
        """Generate a secure random token"""
        return secrets.token_hex(32)
    
    @staticmethod
    def generate_invite_code():
        """Generate a unique 8-character invite code"""
        import string
        chars = string.ascii_uppercase + string.digits
        while True:
            code = ''.join(secrets.choice(chars) for _ in range(8))
            # Check if code already exists
            with get_db() as conn:
                cursor = conn.cursor()
                cursor.execute('SELECT id FROM servers WHERE invite_code = ?', (code,))
                if not cursor.fetchone():
                    return code
    
    # ===== User Operations =====
    
    @staticmethod
    def create_user(username, password):
        """Create a new user"""
        password_hash = Database.hash_password(password)
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO users (username, password_hash) VALUES (?, ?)',
                (username, password_hash)
            )
            return cursor.lastrowid
    
    @staticmethod
    def authenticate_user(username, password):
        """Authenticate user and return user_id"""
        password_hash = Database.hash_password(password)
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT id FROM users WHERE username = ? AND password_hash = ?',
                (username, password_hash)
            )
            result = cursor.fetchone()
            return result['id'] if result else None
    
    @staticmethod
    def get_user_by_username(username):
        """Get user by username"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
            return cursor.fetchone()
    
    @staticmethod
    def get_user_by_id(user_id):
        """Get user by ID"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE id = ?', (user_id,))
            return cursor.fetchone()
    
    @staticmethod
    def update_profile_picture(user_id, picture_path):
        """Update user profile picture"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE users SET profile_picture = ? WHERE id = ?',
                (picture_path, user_id)
            )
    
    # ===== Session Operations =====
    
    @staticmethod
    def create_session(user_id):
        """Create a new session and return token"""
        token = Database.generate_token()
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO sessions (token, user_id) VALUES (?, ?)',
                (token, user_id)
            )
        return token
    
    @staticmethod
    def get_user_by_token(token):
        """Get user_id by session token"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT user_id FROM sessions WHERE token = ?',
                (token,)
            )
            result = cursor.fetchone()
            return result['user_id'] if result else None
    
    @staticmethod
    def delete_session(token):
        """Delete a session"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM sessions WHERE token = ?', (token,))
    
    # ===== Server Operations =====
    
    @staticmethod
    def create_server(name, owner_id, description=None, password=None):
        """Create a new server and add default channel"""
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Generate invite code
            invite_code = Database.generate_invite_code()
            
            # Hash password if provided
            password_hash = Database.hash_password(password) if password else None
            
            # Create server
            cursor.execute(
                'INSERT INTO servers (name, description, owner_id, invite_code, password_hash) VALUES (?, ?, ?, ?, ?)',
                (name, description, owner_id, invite_code, password_hash)
            )
            server_id = cursor.lastrowid
            
            # Add owner as member
            cursor.execute(
                'INSERT INTO server_members (server_id, user_id) VALUES (?, ?)',
                (server_id, owner_id)
            )
            
            # Grant owner all permissions
            for perm in ['view', 'message', 'manage', 'create_channel', 'delete_channel']:
                cursor.execute(
                    'INSERT INTO permissions (user_id, server_id, permission_type) VALUES (?, ?, ?)',
                    (owner_id, server_id, perm)
                )
            
            # Create default general channel
            cursor.execute(
                'INSERT INTO channels (server_id, name, description) VALUES (?, ?, ?)',
                (server_id, 'general', 'General chat')
            )
            
            return server_id
    
    @staticmethod
    def get_user_servers(user_id):
        """Get all servers a user is a member of"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT s.* FROM servers s
                JOIN server_members sm ON s.id = sm.server_id
                WHERE sm.user_id = ?
                ORDER BY s.name
            ''', (user_id,))
            return cursor.fetchall()
    
    @staticmethod
    def get_server(server_id):
        """Get server by ID"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM servers WHERE id = ?', (server_id,))
            return cursor.fetchone()
    
    @staticmethod
    def get_server_by_invite_code(invite_code):
        """Get server by invite code"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM servers WHERE invite_code = ?', (invite_code,))
            return cursor.fetchone()
    
    @staticmethod
    def verify_server_password(server_id, password):
        """Verify server password"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT password_hash FROM servers WHERE id = ?', (server_id,))
            result = cursor.fetchone()
            
            if not result:
                return False
            
            # If no password set, allow access
            if not result['password_hash']:
                return True
            
            # If password provided, check it
            if password:
                return result['password_hash'] == Database.hash_password(password)
            
            return False
    
    @staticmethod
    def join_server(server_id, user_id, password=None):
        """Add user to server"""
        # Verify password if server has one
        if not Database.verify_server_password(server_id, password):
            return False
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT OR IGNORE INTO server_members (server_id, user_id) VALUES (?, ?)',
                (server_id, user_id)
            )
            
            # Grant default view and message permissions
            cursor.execute(
                'INSERT OR IGNORE INTO permissions (user_id, server_id, permission_type) VALUES (?, ?, ?)',
                (user_id, server_id, 'view')
            )
            cursor.execute(
                'INSERT OR IGNORE INTO permissions (user_id, server_id, permission_type) VALUES (?, ?, ?)',
                (user_id, server_id, 'message')
            )
        
        return True
    
    @staticmethod
    def join_server_by_code(invite_code, user_id, password=None):
        """Join server by invite code"""
        server = Database.get_server_by_invite_code(invite_code)
        if not server:
            return None, "Invalid invite code"
        
        success = Database.join_server(server['id'], user_id, password)
        if not success:
            return None, "Incorrect password"
        
        return server['id'], None
    
    # ===== Channel Operations =====
    
    @staticmethod
    def create_channel(server_id, name, description=None):
        """Create a new channel"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO channels (server_id, name, description) VALUES (?, ?, ?)',
                (server_id, name, description)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_server_channels(server_id):
        """Get all channels for a server"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM channels WHERE server_id = ? ORDER BY position, name',
                (server_id,)
            )
            return cursor.fetchall()
    
    @staticmethod
    def get_channel(channel_id):
        """Get channel by ID"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM channels WHERE id = ?', (channel_id,))
            return cursor.fetchone()
    
    @staticmethod
    def delete_channel(channel_id):
        """Delete a channel"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('DELETE FROM channels WHERE id = ?', (channel_id,))
    
    # ===== Permission Operations =====
    
    @staticmethod
    def has_permission(user_id, server_id, permission_type, channel_id=None):
        """Check if user has a specific permission"""
        with get_db() as conn:
            cursor = conn.cursor()
            
            # Check server-level permission
            cursor.execute('''
                SELECT granted FROM permissions
                WHERE user_id = ? AND server_id = ? AND channel_id IS NULL AND permission_type = ?
            ''', (user_id, server_id, permission_type))
            
            result = cursor.fetchone()
            if result and result['granted']:
                return True
            
            # Check channel-level permission if channel_id provided
            if channel_id:
                cursor.execute('''
                    SELECT granted FROM permissions
                    WHERE user_id = ? AND server_id = ? AND channel_id = ? AND permission_type = ?
                ''', (user_id, server_id, channel_id, permission_type))
                
                result = cursor.fetchone()
                return result['granted'] if result else False
            
            return False
    
    @staticmethod
    def grant_permission(user_id, server_id, permission_type, channel_id=None):
        """Grant a permission to a user"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO permissions (user_id, server_id, channel_id, permission_type, granted)
                VALUES (?, ?, ?, ?, 1)
            ''', (user_id, server_id, channel_id, permission_type))
    
    # ===== Message Operations =====
    
    @staticmethod
    def create_message(user_id, channel_id, content, attachments=None):
        """Create a new message"""
        attachments_json = json.dumps(attachments) if attachments else None
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO messages (user_id, channel_id, content, attachments) VALUES (?, ?, ?, ?)',
                (user_id, channel_id, content, attachments_json)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_messages(channel_id, since_id=0, limit=100):
        """Get messages from a channel"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT m.*, u.username, u.profile_picture
                FROM messages m
                JOIN users u ON m.user_id = u.id
                WHERE m.channel_id = ? AND m.id > ?
                ORDER BY m.created_at ASC
                LIMIT ?
            ''', (channel_id, since_id, limit))
            
            messages = []
            for row in cursor.fetchall():
                msg = dict(row)
                if msg['attachments']:
                    msg['attachments'] = json.loads(msg['attachments'])
                messages.append(msg)
            
            return messages
    
    # ===== Emoji Operations =====
    
    @staticmethod
    def create_emoji(server_id, name, image_path, created_by):
        """Create a custom emoji"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO emojis (server_id, name, image_path, created_by) VALUES (?, ?, ?, ?)',
                (server_id, name, image_path, created_by)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_server_emojis(server_id):
        """Get all custom emojis for a server"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'SELECT * FROM emojis WHERE server_id = ? OR server_id IS NULL ORDER BY name',
                (server_id,)
            )
            return cursor.fetchall()
    
    # ===== Direct Message Operations =====
    
    @staticmethod
    def send_direct_message(sender_id, receiver_id, content, attachments=None):
        """Send a direct message"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'INSERT INTO direct_messages (sender_id, receiver_id, content, attachments) VALUES (?, ?, ?, ?)',
                (sender_id, receiver_id, content, json.dumps(attachments) if attachments else None)
            )
            return cursor.lastrowid
    
    @staticmethod
    def get_direct_messages(user1_id, user2_id, since_id=0, limit=50):
        """Get direct messages between two users"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT dm.*, 
                    u1.username as sender_username,
                    u1.profile_picture as sender_profile_picture,
                    u2.username as receiver_username,
                    u2.profile_picture as receiver_profile_picture
                FROM direct_messages dm
                JOIN users u1 ON dm.sender_id = u1.id
                JOIN users u2 ON dm.receiver_id = u2.id
                WHERE ((dm.sender_id = ? AND dm.receiver_id = ?) 
                    OR (dm.sender_id = ? AND dm.receiver_id = ?))
                    AND dm.id > ?
                ORDER BY dm.created_at ASC
                LIMIT ?
            ''', (user1_id, user2_id, user2_id, user1_id, since_id, limit))
            
            messages = []
            for row in cursor.fetchall():
                msg = dict(row)
                if msg['attachments']:
                    msg['attachments'] = json.loads(msg['attachments'])
                messages.append(msg)
            
            return messages
    
    @staticmethod
    def get_dm_conversations(user_id):
        """Get list of users that have DM conversations with the given user"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute('''
                SELECT DISTINCT 
                    CASE 
                        WHEN dm.sender_id = ? THEN dm.receiver_id
                        ELSE dm.sender_id
                    END as other_user_id,
                    u.username,
                    u.profile_picture,
                    (SELECT content FROM direct_messages 
                     WHERE (sender_id = ? AND receiver_id = other_user_id) 
                        OR (sender_id = other_user_id AND receiver_id = ?)
                     ORDER BY created_at DESC LIMIT 1) as last_message,
                    (SELECT created_at FROM direct_messages 
                     WHERE (sender_id = ? AND receiver_id = other_user_id) 
                        OR (sender_id = other_user_id AND receiver_id = ?)
                     ORDER BY created_at DESC LIMIT 1) as last_message_time,
                    (SELECT COUNT(*) FROM direct_messages 
                     WHERE sender_id = other_user_id AND receiver_id = ? AND read = 0) as unread_count
                FROM direct_messages dm
                JOIN users u ON u.id = CASE 
                    WHEN dm.sender_id = ? THEN dm.receiver_id
                    ELSE dm.sender_id
                END
                WHERE dm.sender_id = ? OR dm.receiver_id = ?
                ORDER BY last_message_time DESC
            ''', (user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id, user_id))
            
            return cursor.fetchall()
    
    @staticmethod
    def mark_dms_as_read(user_id, other_user_id):
        """Mark all DMs from other_user as read"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                'UPDATE direct_messages SET read = 1 WHERE sender_id = ? AND receiver_id = ? AND read = 0',
                (other_user_id, user_id)
            )
    
    @staticmethod
    def search_users(query, exclude_user_id=None):
        """Search for users by username"""
        with get_db() as conn:
            cursor = conn.cursor()
            if exclude_user_id:
                cursor.execute(
                    'SELECT id, username, profile_picture FROM users WHERE username LIKE ? AND id != ? LIMIT 20',
                    (f'%{query}%', exclude_user_id)
                )
            else:
                cursor.execute(
                    'SELECT id, username, profile_picture FROM users WHERE username LIKE ? LIMIT 20',
                    (f'%{query}%',)
                )
            return cursor.fetchall()


if __name__ == '__main__':
    # Initialize database when run directly
    init_database()
    print("Database setup complete!")
