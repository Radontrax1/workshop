#!/usr/bin/env python3
import os
import subprocess
import threading
import json
import time
import uuid
import platform
from datetime import datetime, timedelta
from flask import Flask, render_template, request, jsonify, send_from_directory, session
from flask_cors import CORS
from werkzeug.utils import secure_filename
import re

# Import our GMA extractor
from gma_extractor import GMAExtractor

app = Flask(__name__)
CORS(app)

# Configure session
app.secret_key = 'steam-workshop-downloader-secret-key-2024'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)

# Detect operating system
IS_WINDOWS = platform.system().lower() == 'windows'

# Configuration based on OS
if IS_WINDOWS:
    DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), 'static', 'downloads')
    STEAMCMD_PATH = os.path.join(os.path.dirname(__file__), 'steamcmd.exe')
else:
    DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), 'static', 'downloads')
    STEAMCMD_PATH = os.path.join(os.path.dirname(__file__), 'steamcmd.sh')

# Ensure download directory exists
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Global variables for tracking downloads (session-based)
session_downloads = {}
download_threads = {}
gma_extractor = GMAExtractor()

class SessionManager:
    def __init__(self):
        self.sessions = {}
        self.session_timeout = timedelta(hours=24)
    
    def get_session_id(self):
        """Get or create session ID"""
        if 'session_id' not in session:
            session_id = str(uuid.uuid4())
            session['session_id'] = session_id
            self.sessions[session_id] = {
                'created_at': datetime.now(),
                'downloads': {},
                'last_activity': datetime.now()
            }
            session.permanent = True
        else:
            session_id = session['session_id']
            self.sessions[session_id]['last_activity'] = datetime.now()
        
        return session_id
    
    def cleanup_old_sessions(self):
        """Remove sessions older than timeout"""
        current_time = datetime.now()
        expired_sessions = []
        
        for session_id, session_data in self.sessions.items():
            if current_time - session_data['last_activity'] > self.session_timeout:
                expired_sessions.append(session_id)
        
        for session_id in expired_sessions:
            del self.sessions[session_id]
            # Clean up downloads for expired sessions
            if session_id in session_downloads:
                del session_downloads[session_id]
    
    def get_session_downloads(self, session_id):
        """Get downloads for specific session"""
        return self.sessions.get(session_id, {}).get('downloads', {})

session_manager = SessionManager()

class EnhancedSteamDownloader:
    def __init__(self):
        self.steamcmd_path = STEAMCMD_PATH
        self.download_dir = DOWNLOAD_DIR
        self.is_windows = IS_WINDOWS
    
    def validate_workshop_url(self, url):
        """Extract workshop ID from Steam Workshop URL"""
        patterns = [
            r'steamcommunity\.com/sharedfiles/filedetails/\?id=(\d+)',
            r'steamcommunity\.com/workshop/filedetails/\?id=(\d+)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None
    
    def validate_game_id(self, game_id):
        """Validate game ID is numeric"""
        return game_id.isdigit() if game_id else False
    
    def is_gmod_game(self, game_id):
        """Check if this is Garry's Mod (supports GMA files)"""
        return game_id == '4000'
    
    def download_workshop_item(self, session_id, game_id, workshop_id, download_id):
        """Download a workshop item using steamcmd"""
        try:
            # Initialize download status
            if session_id not in session_downloads:
                session_downloads[session_id] = {}
            
            session_downloads[session_id][download_id] = {
                'status': 'starting',
                'progress': 0,
                'message': f'Starting download for item {workshop_id}...',
                'game_id': game_id,
                'workshop_id': workshop_id,
                'start_time': time.time(),
                'session_id': session_id
            }
            
            # Create session-specific download directory
            if self.is_windows:
                game_download_dir = os.path.join(self.download_dir, session_id, f'game_{game_id}').replace('\\', '\\\\')
            else:
                game_download_dir = os.path.join(self.download_dir, session_id, f'game_{game_id}')
            
            os.makedirs(game_download_dir, exist_ok=True)
            
            # Build steamcmd command
            command = [
                self.steamcmd_path,
                '+force_install_dir', game_download_dir,
                '+login', 'anonymous',
                '+workshop_download_item', game_id, workshop_id,
                '+quit'
            ]
            
            session_downloads[session_id][download_id]['status'] = 'downloading'
            session_downloads[session_id][download_id]['message'] = 'Downloading workshop item...'
            
            # Execute steamcmd
            if self.is_windows:
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = subprocess.SW_HIDE
                
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    universal_newlines=True,
                    startupinfo=startupinfo
                )
            else:
                process = subprocess.Popen(
                    command,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )
            
            # Monitor the process
            output_lines = []
            while True:
                output = process.stdout.readline()
                if output == '' and process.poll() is not None:
                    break
                if output:
                    output_lines.append(output.strip())
                    
                    # Update progress based on output
                    if 'Downloading item' in output:
                        session_downloads[session_id][download_id]['progress'] = 25
                        session_downloads[session_id][download_id]['message'] = 'Download started...'
                    elif 'Downloading' in output and '%' in output:
                        match = re.search(r'(\d+)%', output)
                        if match:
                            progress = int(match.group(1))
                            session_downloads[session_id][download_id]['progress'] = 25 + (progress * 0.5)
                    elif 'Success' in output or 'completed' in output.lower():
                        session_downloads[session_id][download_id]['progress'] = 75
                        session_downloads[session_id][download_id]['message'] = 'Download completed, checking for GMA files...'
            
            # Get the final result
            return_code = process.poll()
            stderr_output = process.stderr.read()
            
            if return_code == 0:
                session_downloads[session_id][download_id]['progress'] = 80
                session_downloads[session_id][download_id]['message'] = 'Processing downloaded files...'
                
                # Get downloaded files
                downloaded_files = self.get_downloaded_files(game_download_dir, workshop_id)
                session_downloads[session_id][download_id]['files'] = downloaded_files
                
                # Check if this is Garry's Mod and extract GMA files
                if self.is_gmod_game(game_id):
                    session_downloads[session_id][download_id]['message'] = 'Extracting GMA files...'
                    gma_files = self.extract_gma_files(session_id, game_id, workshop_id, game_download_dir)
                    session_downloads[session_id][download_id]['extracted_files'] = gma_files
                    session_downloads[session_id][download_id]['message'] = f'Extraction complete! Extracted {len(gma_files)} files from GMA archives.'
                
                session_downloads[session_id][download_id]['status'] = 'completed'
                session_downloads[session_id][download_id]['progress'] = 100
                session_downloads[session_id][download_id]['message'] = 'Download and extraction completed successfully!'
                session_downloads[session_id][download_id]['end_time'] = time.time()
            else:
                session_downloads[session_id][download_id]['status'] = 'error'
                session_downloads[session_id][download_id]['message'] = f'Download failed: {stderr_output}'
                session_downloads[session_id][download_id]['end_time'] = time.time()
            
        except Exception as e:
            session_downloads[session_id][download_id]['status'] = 'error'
            session_downloads[session_id][download_id]['message'] = f'Error: {str(e)}'
            session_downloads[session_id][download_id]['end_time'] = time.time()
    
    def extract_gma_files(self, session_id, game_id, workshop_id, game_download_dir):
        """Extract GMA files for Garry's Mod"""
        extracted_files = []
        
        # Look for GMA files in the downloaded content
        workshop_content_dir = os.path.join(game_download_dir, 'steamapps', 'workshop', 'content', game_id, workshop_id)
        
        if not os.path.exists(workshop_content_dir):
            return extracted_files
        
        # Create extraction directory
        extract_dir = os.path.join(game_download_dir, 'extracted', workshop_id)
        os.makedirs(extract_dir, exist_ok=True)
        
        # Find all GMA files
        for root, dirs, files in os.walk(workshop_content_dir):
            for file in files:
                if file.lower().endswith('.gma'):
                    gma_path = os.path.join(root, file)
                    
                    # Extract GMA file
                    success, result = gma_extractor.extract_gma(gma_path, extract_dir)
                    
                    if success:
                        extracted_files.extend(result.get('extracted_files', []))
                    else:
                        print(f"Failed to extract {file}: {result}")
        
        return extracted_files
    
    def get_downloaded_files(self, game_dir, workshop_id):
        """Get list of downloaded files for a workshop item"""
        files = []
        workshop_dir = os.path.join(game_dir, 'steamapps', 'workshop', 'content')
        
        # Look for the workshop item directory
        for root, dirs, filenames in os.walk(workshop_dir):
            for dirname in dirs:
                if dirname == workshop_id:
                    item_path = os.path.join(root, dirname)
                    for file_root, _, filenames in os.walk(item_path):
                        for filename in filenames:
                            rel_path = os.path.relpath(os.path.join(file_root, filename), game_dir)
                            files.append(rel_path)
        
        return files

# Initialize downloader
downloader = EnhancedSteamDownloader()

@app.before_request
def before_request():
    """Clean up old sessions before each request"""
    session_manager.cleanup_old_sessions()

@app.route('/')
def index():
    """Main page"""
    return render_template('enhanced_index.html')

@app.route('/api/download', methods=['POST'])
def start_download():
    """Start a workshop download"""
    session_id = session_manager.get_session_id()
    
    data = request.json
    workshop_url = data.get('workshop_url', '').strip()
    game_id = data.get('game_id', '').strip()
    
    # Validate inputs
    if not workshop_url or not game_id:
        return jsonify({'error': 'Workshop URL and Game ID are required'}), 400
    
    workshop_id = downloader.validate_workshop_url(workshop_url)
    if not workshop_id:
        return jsonify({'error': 'Invalid Steam Workshop URL'}), 400
    
    if not downloader.validate_game_id(game_id):
        return jsonify({'error': 'Invalid Game ID'}), 400
    
    # Generate unique download ID
    download_id = f"{int(time.time())}_{game_id}_{workshop_id}"
    
    # Start download in background thread
    thread = threading.Thread(
        target=downloader.download_workshop_item,
        args=(session_id, game_id, workshop_id, download_id)
    )
    thread.daemon = True
    thread.start()
    
    download_threads[download_id] = thread
    
    return jsonify({
        'download_id': download_id,
        'session_id': session_id,
        'message': 'Download started',
        'game_id': game_id,
        'workshop_id': workshop_id,
        'is_gmod': downloader.is_gmod_game(game_id)
    })

@app.route('/api/status/<download_id>')
def get_download_status(download_id):
    """Get status of a download"""
    session_id = session_manager.get_session_id()
    
    if session_id not in session_downloads or download_id not in session_downloads[session_id]:
        return jsonify({'error': 'Download not found'}), 404
    
    return jsonify(session_downloads[session_id][download_id])

@app.route('/api/downloads')
def list_downloads():
    """List all downloads for current session"""
    session_id = session_manager.get_session_id()
    return jsonify(session_manager.get_session_downloads(session_id))

@app.route('/downloads/<path:filename>')
def download_file(filename):
    """Serve downloaded files"""
    # Security: only allow downloads from the user's session directory
    session_id = session_manager.get_session_id()
    safe_path = filename.lstrip('/')
    user_download_dir = os.path.join(DOWNLOAD_DIR, session_id)
    
    # Prevent directory traversal
    if '..' in safe_path or safe_path.startswith('/'):
        return jsonify({'error': 'Access denied'}), 403
    
    file_path = os.path.join(user_download_dir, safe_path)
    if not os.path.exists(file_path):
        return jsonify({'error': 'File not found'}), 404
    
    return send_from_directory(user_download_dir, safe_path)

@app.route('/api/game-info')
def get_game_info():
    """Get common game information"""
    games = {
        '4000': {'name': "Garry's Mod", 'type': 'game', 'supports_gma': True},
        '730': {'name': 'Counter-Strike: Global Offensive', 'type': 'game', 'supports_gma': False},
        '440': {'name': 'Team Fortress 2', 'type': 'game', 'supports_gma': False},
        '570': {'name': 'Dota 2', 'type': 'game', 'supports_gma': False},
        '107410': {'name': 'Arma 3', 'type': 'game', 'supports_gma': False},
        '252490': {'name': 'Rust', 'type': 'game', 'supports_gma': False},
        '294100': {'name': 'RimWorld', 'type': 'game', 'supports_gma': False},
        '108600': {'name': 'Project Zomboid', 'type': 'game', 'supports_gma': False},
        '346110': {'name': 'Grounded', 'type': 'game', 'supports_gma': False},
        '211820': {'name': 'Starbound', 'type': 'game', 'supports_gma': False},
        '251570': {'name': '7 Days to Die', 'type': 'game', 'supports_gma': False},
        '223250': {'name': 'The Forest', 'type': 'game', 'supports_gma': False},
        '556450': {'name': 'Left 4 Dead 2', 'type': 'game', 'supports_gma': False},
        '550': {'name': 'Left 4 Dead', 'type': 'game', 'supports_gma': False},
        '500': {'name': 'Portal 2', 'type': 'game', 'supports_gma': False},
        '220': {'name': 'Half-Life 2', 'type': 'game', 'supports_gma': False},
        '240': {'name': 'Counter-Strike: Source', 'type': 'game', 'supports_gma': False},
        '300': {'name': 'Day of Defeat: Source', 'type': 'game', 'supports_gma': False},
        '320': {'name': 'Half-Life 2: Deathmatch', 'type': 'game', 'supports_gma': False},
        '340': {'name': 'Half-Life 2: Lost Coast', 'type': 'game', 'supports_gma': False},
        '360': {'name': 'Half-Life Deathmatch: Source', 'type': 'game', 'supports_gma': False},
        '380': {'name': 'Half-Life 2: Episode One', 'type': 'game', 'supports_gma': False},
        '400': {'name': 'Portal', 'type': 'game', 'supports_gma': False},
        '420': {'name': 'Half-Life 2: Episode Two', 'type': 'game', 'supports_gma': False},
        '620': {'name': 'Portal 2', 'type': 'game', 'supports_gma': False}
    }
    
    return jsonify(games)

@app.route('/api/session-info')
def get_session_info():
    """Get current session information"""
    session_id = session_manager.get_session_id()
    return jsonify({
        'session_id': session_id,
        'total_downloads': len(session_manager.get_session_downloads(session_id)),
        'session_age': str(datetime.now() - session_manager.sessions[session_id]['created_at'])
    })

if __name__ == '__main__':
    print(f"Starting Enhanced Steam Workshop Downloader for {platform.system()}")
    print(f"SteamCMD path: {STEAMCMD_PATH}")
    print(f"Download directory: {DOWNLOAD_DIR}")
    print("Features:")
    print("- Session-based caching (private downloads)")
    print("- GMA file extraction for Garry's Mod")
    print("- Multi-user support")
    
    # Check if steamcmd exists
    if not os.path.exists(STEAMCMD_PATH):
        print(f"WARNING: {STEAMCMD_PATH} not found!")
        if IS_WINDOWS:
            print("Please download steamcmd.exe from: https://steamcdn-a.akamaihd.net/client/installer/steamcmd.zip")
        else:
            print("Please download steamcmd.sh from: https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz")
    
    # Run the app
    app.run(host='0.0.0.0', port=8082, debug=True)