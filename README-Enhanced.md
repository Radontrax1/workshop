# Enhanced Steam Workshop Downloader

🚀 **Advanced Steam Workshop downloader with GMA extraction and private sessions!**

## ✨ **New Features**

### 🎯 **Session-Based Private Caching**
- **Complete Privacy**: Each user gets their own isolated session
- **No Shared History**: Downloads are private to your session only
- **Automatic Cleanup**: Sessions expire after 24 hours
- **Multi-User Safe**: Multiple users can use the site simultaneously without seeing each other's downloads

### 📦 **GMA File Extraction**
- **Automatic GMA Extraction**: Garry's Mod addons are automatically extracted
- **Full File Access**: Access all files inside GMA archives
- **Progress Tracking**: See extraction progress in real-time
- **File Browsing**: Browse extracted files through the web interface

### 🛡️ **Enhanced Security**
- **Session Isolation**: Each session has its own download directory
- **File Access Control**: Users can only access their own files
- **Path Traversal Protection**: Prevents unauthorized file access
- **Secure File Serving**: All file downloads go through security checks

## 🌐 **Access Your Enhanced Downloader**

**Enhanced Version**: https://8082-942909e6-ebcc-4070-a5f4-6fc0b03b3703.sandbox-service.public.prod.myninja.ai

## 🎮 **How It Works**

### **For Regular Games**
1. Enter Steam Workshop URL
2. Select game from dropdown
3. Download starts immediately
4. Files are available in download browser

### **For Garry's Mod (with GMA Extraction)**
1. Enter GMod Workshop URL
2. Select "Garry's Mod" from dropdown
3. Download starts with GMA extraction
4. Watch extraction progress
5. Access extracted files through file browser
6. Browse individual files inside GMA archives

## 📋 **Supported Games**

| Game | Game ID | GMA Support | Notes |
|------|---------|-------------|-------|
| **Garry's Mod** | 4000 | ✅ Yes | Automatic GMA extraction |
| Counter-Strike: Global Offensive | 730 | ❌ No | Direct file download |
| Team Fortress 2 | 440 | ❌ No | Direct file download |
| Rust | 252490 | ❌ No | Direct file download |
| Arma 3 | 107410 | ❌ No | Direct file download |
| *And 20+ more games* | | | |

## 🔧 **Technical Improvements**

### **Session Management**
- **Unique Session IDs**: Each user gets a UUID-based session
- **Session Tracking**: Tracks session age, activity, and download count
- **Automatic Cleanup**: Removes expired sessions and their data
- **Session Timeout**: 24-hour session lifetime with activity refresh

### **GMA Extraction**
- **Python-Based Extractor**: Custom GMA file parser and extractor
- **Format Support**: Full GMA format specification implementation
- **Error Handling**: Robust error handling for corrupted files
- **Metadata Extraction**: Extracts addon information (title, author, description)

### **Enhanced API**
```bash
# Session information
GET /api/session-info

# Session-specific downloads
GET /api/downloads

# Secure file serving
GET /downloads/{session_id}/{file_path}
```

### **Security Features**
- **Session Validation**: All API calls validate session ownership
- **File Path Sanitization**: Prevents directory traversal attacks
- **Access Control**: Users can only access their own files
- **Input Validation**: Comprehensive input validation and sanitization

## 📁 **Directory Structure**

```
steam-workshop-downloader/
├── enhanced_app.py              # Enhanced Flask application
├── gma_extractor.py             # Python GMA extractor
├── app.py                       # Original version (for reference)
├── templates/
│   ├── enhanced_index.html      # Enhanced web interface
│   └── index.html               # Original interface
├── static/
│   ├── css/
│   │   ├── enhanced_style.css   # Enhanced styles
│   │   └── style.css            # Original styles
│   ├── js/
│   │   ├── enhanced_app.js      # Enhanced frontend
│   │   └── app.js               # Original frontend
│   └── downloads/               # User sessions directory
│       └── {session_id}/        # Per-session downloads
│           ├── game_{game_id}/
│           └── extracted/        # Extracted GMA files
├── steamcmd.sh                  # SteamCMD executable
└── README-Enhanced.md           # This file
```

## 🚀 **Installation & Setup**

### **Quick Start**
1. Download the enhanced version files
2. Install dependencies: `pip install flask flask-cors requests`
3. Download steamcmd: `curl -sqL "https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz" | tar zxvf -`
4. Run enhanced app: `python3 enhanced_app.py`
5. Access at: `http://localhost:8082`

### **Dependencies**
- Python 3.7+
- Flask 3.1.2+
- Flask-CORS 6.0.1+
- Requests 2.32.5+
- SteamCMD (auto-downloaded)

## 🔍 **How Sessions Work**

### **Session Creation**
- When you first visit the site, a unique session ID is created
- Session ID is stored in browser cookies
- Each session has its own download directory

### **Privacy Guarantees**
- **Download History**: Only visible to you
- **File Access**: Only your files are accessible
- **Session Isolation**: Completely separate from other users
- **No Shared Data**: Nothing is shared between sessions

### **Session Lifecycle**
1. **Created**: When you first visit the site
2. **Active**: For 24 hours from last activity
3. **Cleanup**: Automatically removed after timeout
4. **Data Deletion**: All downloads and files are deleted

## 🎯 **GMA Extraction Details**

### **What Gets Extracted**
- All files inside GMA archives
- File structure preserved
- Metadata extracted (addon info)
- Original GMA files also available

### **Extraction Process**
1. Download completes from Steam
2. GMA files are detected automatically
3. Files are extracted to separate directory
4. Progress is shown in real-time
5. Extracted files are browsable

### **File Access**
- **Original Downloads**: Access via "Files" button
- **Extracted Content**: Access via "Extracted Files" section
- **Individual Files**: Download any specific file
- **File Browser**: Browse entire extracted directory

## 🛠️ **API Endpoints**

### **Enhanced Endpoints**
```bash
# Get current session info
GET /api/session-info
Response: {
    "session_id": "uuid",
    "total_downloads": 5,
    "session_age": "0:15:30"
}

# Start download (creates session automatically)
POST /api/download
Body: {
    "workshop_url": "https://steamcommunity.com/...",
    "game_id": "4000"
}

# Get session-specific downloads
GET /api/downloads
Response: {
    "download_id": {
        "status": "completed",
        "extracted_files": ["lua/file.lua", "model.mdl"],
        "session_id": "uuid"
    }
}

# Secure file access
GET /downloads/{session_id}/{path}
# Only allows access to own session files
```

## 🔒 **Security Implementation**

### **Session Security**
- **Secret Key**: Secure Flask session configuration
- **Session Validation**: Every API call validates session
- **CSRF Protection**: Built-in Flask CSRF protection
- **Secure Cookies**: HTTP-only, secure session cookies

### **File Security**
- **Path Validation**: All file paths are validated and sanitized
- **Directory Traversal**: Prevents access outside session directory
- **File Type Checking**: Validates file access permissions
- **Access Control**: Users can only access their own files

## 📊 **Performance Features**

### **Optimizations**
- **Background Processing**: Downloads run in background threads
- **Progress Polling**: Intelligent polling (faster for active downloads)
- **Session Cleanup**: Automatic cleanup of expired data
- **Memory Management**: Efficient memory usage for large downloads

### **Scalability**
- **Multi-Session**: Supports unlimited concurrent sessions
- **Thread Safety**: Thread-safe session management
- **Resource Cleanup**: Automatic cleanup of completed downloads
- **Load Balancing**: Efficient resource usage

## 🐛 **Troubleshooting**

### **Common Issues**
1. **Session Not Working**: Clear browser cookies and refresh
2. **GMA Extraction Failed**: Check if file is a valid GMA archive
3. **Download Stuck**: Check steamcmd installation and internet
4. **File Access Denied**: Verify session permissions

### **Debug Mode**
- Enable debug mode in `enhanced_app.py`
- Check browser console for JavaScript errors
- Monitor server logs for detailed error messages
- Verify session ID in browser cookies

## 🚀 **Future Enhancements**

### **Planned Features**
- [ ] WebDAV support for extracted files
- [ ] Batch download functionality
- [ ] Download queue management
- [ ] File preview in browser
- [ ] Download history export
- [ ] Mobile app interface

### **Advanced Features**
- [ ] Docker deployment
- [ ] Redis session storage
- [ ] Download analytics
- [ ] User accounts (optional)
- [ ] API rate limiting

## 📄 **License**

MIT License - feel free to use and modify for your needs!

## 🤝 **Contributing**

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

**🎉 Enhanced with GMA extraction and complete privacy!**

Enjoy your private, feature-rich Steam Workshop downloading experience! 🚀