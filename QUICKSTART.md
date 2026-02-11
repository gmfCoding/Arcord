# Arcord v2.0 - Quick Start Guide

## What's New in v2.0

Arcord has been completely rebuilt with powerful new features:

### Major Features Added
1. **Multiple Servers** - Create and join multiple servers, each with its own channels
2. **Channels** - Organize conversations with channels in each server
3. **Permissions System** - Control who can view, message, and manage channels
4. **File Uploads** - Share images, GIFs, and files in messages
5. **Profile Pictures** - Upload custom profile pictures
6. **Custom Emojis** - Add server-specific emojis with `:emoji_name:` syntax
7. **SQLite Database** - All data is now persisted in a database

## Getting Started

### 1. Start the Server

```bash
cd /workspaces/Arcord/server
python3 server.py
```

The server will:
- Initialize the SQLite database (if not exists)
- Create upload directories
- Start listening on http://0.0.0.0:8000

### 2. Open the Application

Navigate to `http://localhost:8000` in your browser.

### 3. Create an Account

1. Click the **Register** tab
2. Enter a username (min 3 characters)
3. Enter a password (min 6 characters)
4. Click **Create Account**

Upon registration:
- A personal server is automatically created for you
- A default "general" channel is created
- You receive full permissions as the server owner

### 4. Explore the Interface

The interface has three main sections:

**Left Sidebar (Servers)**
- Shows all servers you're a member of
- Click a server icon to switch servers
- Click **+** to create a new server

**Middle Panel (Channels)**
- Shows channels in the selected server
- Click **#** next to "TEXT CHANNELS" to create a channel
- Click a channel to view its messages

**Right Panel (Chat)**
- View and send messages
- Upload files with the 📎 button
- Use emojis with the 😊 button
- View profile with 👤 button

## Common Tasks

### Create a New Server

1. Click the **+** button at the bottom of the server list
2. Enter a server name
3. Optionally add a description
4. Click **Create**

### Create a New Channel

1. Select a server
2. Click the **+** next to "TEXT CHANNELS"
3. Enter a channel name
4. Optionally add a description
5. Click **Create**

Note: Requires `create_channel` permission.

### Send Messages with Files

1. Click the 📎 attachment button
2. Select an image or file
3. Type your message (optional)
4. Click **Send**

### Use Custom Emojis

**View available emojis:**
1. Click the 😊 emoji button
2. View server custom emojis

**Use an emoji in a message:**
- Type `:emoji_name:` in your message
- The emoji will be automatically rendered

**Add custom emojis (requires manage permission):**
1. Contact your server owner
2. They can upload emojis via the emoji management interface

### Upload Profile Picture

1. Click the 👤 profile button
2. Click **Change Picture**
3. Select an image file
4. Your profile picture is updated

## Permissions Explained

### Default Permissions

When you join a server, you receive:
- **view** - Can see channels and read messages
- **message** - Can send messages

### Server Owner Permissions

Server owners automatically get all permissions:
- **view** - View channels
- **message** - Send messages
- **manage** - Manage server settings and emojis
- **create_channel** - Create new channels
- **delete_channel** - Delete channels

## Database

### Location
The database is stored at: `/workspaces/Arcord/server/arcord.db`

### Backup
To backup your data:
```bash
cd /workspaces/Arcord/server
cp arcord.db arcord_backup_$(date +%Y%m%d).db
```

### Reset
To start fresh:
```bash
cd /workspaces/Arcord/server
rm arcord.db
python3 database.py  # Recreate empty database
```

## File Uploads

### Upload Directories

All uploads are stored in `/workspaces/Arcord/server/uploads/`:
- `profile_pictures/` - User profile pictures
- `attachments/` - Message attachments
- `emojis/` - Custom server emojis

### File Limits

Current implementation has no file size limits. For production, consider:
- Max file size limits
- File type validation
- Storage quotas
- Image compression

## Troubleshooting

### Database Errors

If you see database-related errors:
```bash
cd /workspaces/Arcord/server
python3 database.py  # Reinitialize database
```

### Upload Errors

If file uploads fail:
```bash
cd /workspaces/Arcord/server
# Check if upload directories exist
ls -la uploads/
# Recreate if needed
mkdir -p uploads/{profile_pictures,attachments,emojis}
```

### Connection Errors

If the client can't connect to the server:
1. Verify server is running: `ps aux | grep server.py`
2. Check the server port: default is 8000
3. Ensure firewall allows connections

### Messages Not Updating

1. Check browser console (F12) for errors
2. Verify authentication token is valid
3. Try logging out and back in
4. Check if you have permissions for the channel

## Development Tips

### Testing with Multiple Users

1. Open the app in multiple browsers or incognito windows
2. Register different users
3. Create a server and note the server ID
4. Have other users join the server (requires join API call)

### Debugging

Server logs are printed to console:
- User registrations
- Server/channel creation
- Message sending
- File uploads
- Permission checks

### Modifying the Database

To query the database directly:
```bash
cd /workspaces/Arcord/server
sqlite3 arcord.db
# Example queries:
SELECT * FROM users;
SELECT * FROM servers;
SELECT * FROM channels;
.quit
```

## API Testing

Test API endpoints with curl:

```bash
# Register
curl -X POST http://localhost:8000/api/register \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"test123456"}'

# Login
TOKEN=$(curl -X POST http://localhost:8000/api/login \
  -H "Content-Type: application/json" \
  -d '{"username":"testuser","password":"test123456"}' | grep -o '"token":"[^"]*' | cut -d'"' -f4)

# Get servers
curl http://localhost:8000/api/servers \
  -H "Authorization: Bearer $TOKEN"

# Create channel
curl -X POST http://localhost:8000/api/servers/1/channels \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $TOKEN" \
  -d '{"name":"test-channel"}'
```

## Next Steps

Now that you're familiar with Arcord v2.0:

1. Invite friends to join your server
2. Create channels for different topics
3. Upload custom emojis to personalize your server
4. Explore the permissions system
5. Share images and files in messages

## Support

For issues or questions:
- Check the main [README.md](README.md)
- Review [DEVELOPMENT.md](DEVELOPMENT.md)
- Check server logs for error messages

---

**Enjoy chatting with Arcord v2.0!** 🗨️
