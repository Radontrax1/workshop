#!/usr/bin/env python3
import os
import subprocess
import threading
import json
import time
from flask import Flask, render_template, request, jsonify, send_from_directory
from flask_cors import CORS
import re
from urllib.parse import urlparse, parse_qs

app = Flask(__name__)
CORS(app)

# Configuration
DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), 'static', 'downloads')
STEAMCMD_PATH = os.path.join(os.path.dirname(__file__), 'steamcmd.sh')

# Ensure download directory exists
os.makedirs(DOWNLOAD_DIR, exist_ok=True)

# Global variables for tracking downloads
download_status = {}
download_threads = {}

# Game database with Steam AppIDs
GAME_DATABASE = {
    'garrys_mod': {
        'name': "Garry's Mod",
        'app_id': '4000',
        'description': 'Physics sandbox game',
        'workshop_url': 'https://steamcommunity.com/app/4000/workshop/'
    },
    'team_fortress_2': {
        'name': 'Team Fortress 2',
        'app_id': '440',
        'description': 'Free-to-play multiplayer shooter',
        'workshop_url': 'https://steamcommunity.com/app/440/workshop/'
    },
    'left_4_dead_2': {
        'name': 'Left 4 Dead 2',
        'app_id': '550',
        'description': 'Cooperative zombie survival',
        'workshop_url': 'https://steamcommunity.com/app/550/workshop/'
    },
    'portal_2': {
        'name': 'Portal 2',
        'app_id': '620',
        'description': 'Physics-based puzzle platformer',
        'workshop_url': 'https://steamcommunity.com/app/620/workshop/'
    },
    'civilization_v': {
        'name': 'Civilization V',
        'app_id': '8930',
        'description': 'Turn-based strategy game',
        'workshop_url': 'https://steamcommunity.com/app/8930/workshop/'
    },
    'skyrim': {
        'name': 'The Elder Scrolls V: Skyrim',
        'app_id': '72850',
        'description': 'Open-world RPG',
        'workshop_url': 'https://steamcommunity.com/app/72850/workshop/'
    },
    'cities_skylines': {
        'name': 'Cities: Skylines',
        'app_id': '255710',
        'description': 'City-building simulation',
        'workshop_url': 'https://steamcommunity.com/app/255710/workshop/'
    },
    'rust': {
        'name': 'Rust',
        'app_id': '252490',
        'description': 'Survival game',
        'workshop_url': 'https://steamcommunity.com/app/252490/workshop/'
    },
    'ark': {
        'name': 'ARK: Survival Evolved',
        'app_id': '346110',
        'description': 'Dinosaur survival adventure',
        'workshop_url': 'https://steamcommunity.com/app/346110/workshop/'
    },
    'rocket_league': {
        'name': 'Rocket League',
        'app_id': '252950',
        'description': 'Physics-based soccer with cars',
        'workshop_url': 'https://steamcommunity.com/app/252950/workshop/'
    }
}

def detect_game_id_from_url(url):
    """
    Detect game ID from Steam Workshop URL
    Supports multiple URL formats:
    - https://steamcommunity.com/sharedfiles/filedetails/?id=12345&searchtext=test
    - https://steamcommunity.com/workshop/filedetails/?id=12345
    - https://steamcommunity.com/app/4000/workshop/
    """
    try:
        # Parse the URL
        parsed = urlparse(url)
        
        # Check if it's a Steam Community URL
        if 'steamcommunity.com' in parsed.netloc:
            # Extract workshop file ID
            if 'filedetails' in parsed.path:
                query_params = parse_qs(parsed.query)
                if 'id' in query_params:
                    workshop_id = query_params['id'][0]
                    
                    # Try to determine game by checking the URL structure
                    # Some URLs include the app ID in the path
                    app_match = re.search(r'/app/(\d+)/', parsed.path)
                    if app_match:
                        return app_match.group(1), workshop_id
                    
                    # For workshop file details without app ID, we need to make an educated guess
                    # Default to Garry's Mod (most common workshop content)
                    return '4000', workshop_id
            
            # Extract app ID from app workshop URLs
            elif '/app/' in parsed.path:
                app_match = re.search(r'/app/(\d+)/', parsed.path)
                if app_match:
                    return app_match.group(1), None
    
    except Exception as e:
        print(f"Error parsing URL: {e}")
        return None, None
    
    return None, None

def extract_workshop_id_from_url(url):
    """Extract workshop item ID from Steam URL"""
    try:
        parsed = urlparse(url)
        if 'steamcommunity.com' in parsed.netloc and 'filedetails' in parsed.path:
            query_params = parse_qs(parsed.query)
            if 'id' in query_params:
                return query_params['id'][0]
    except:
        pass
    return None

class SteamDownloader:
    def __init__(self):
        self.steamcmd_path = STEAMCMD_PATH
        self.download_dir = DOWNLOAD_DIR
    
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
    
    def download_workshop_item(self, game_id, workshop_id, download_id):
        """Download a workshop item using steamcmd"""
        try:
            # Update status
            download_status[download_id] = {
                'status': 'starting',
                'progress': 0,
                'message': f'Starting download for item {workshop_id}...',
                'game_id': game_id,
                'workshop_id': workshop_id,
                'start_time': time.time()
            }
            
            # Create download directory for this specific game
            game_download_dir = os.path.join(self.download_dir, f'game_{game_id}')
            os.makedirs(game_download_dir, exist_ok=True)
            
            # Build steamcmd command
            command = [
                self.steamcmd_path,
                '+force_install_dir', game_download_dir,
                '+login', 'anonymous',
                '+workshop_download_item', game_id, workshop_id,
                '+quit'
            ]
            
            download_status[download_id]['status'] = 'downloading'
            download_status[download_id]['message'] = 'Downloading workshop item...'
            
            # Execute steamcmd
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
                        download_status[download_id]['progress'] = 25
                        download_status[download_id]['message'] = 'Download started...'
                    elif 'Downloading' in output and '%' in output:
                        # Extract percentage if available
                        match = re.search(r'(\d+)%', output)
                        if match:
                            progress = int(match.group(1))
                            download_status[download_id]['progress'] = 25 + (progress * 0.6)  # Scale to 25-85%
                    elif 'Success' in output or 'completed' in output.lower():
                        download_status[download_id]['progress'] = 90
                        download_status[download_id]['message'] = 'Download completed successfully!'
            
            # Get the final result
            return_code = process.poll()
            stderr_output = process.stderr.read()
            
            if return_code == 0:
                download_status[download_id]['status'] = 'completed'
                download_status[download_id]['progress'] = 100
                download_status[download_id]['message'] = 'Download completed successfully!'
                download_status[download_id]['files'] = self.get_downloaded_files(game_download_dir, workshop_id)
            else:
                download_status[download_id]['status'] = 'error'
                download_status[download_id]['message'] = f'Download failed: {stderr_output}'
            
            download_status[download_id]['end_time'] = time.time()
            
        except Exception as e:
            download_status[download_id]['status'] = 'error'
            download_status[download_id]['message'] = f'Error: {str(e)}'
            download_status[download_id]['end_time'] = time.time()
    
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
downloader = SteamDownloader()

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/download', methods=['POST'])
def start_download():
    """Start a workshop download with auto-detection support"""
    data = request.json
    workshop_url = data.get('workshop_url', '').strip()
    game_id = data.get('game_id', '').strip()
    
    # Validate workshop URL
    if not workshop_url:
        return jsonify({'error': 'Workshop URL is required'}), 400
    
    workshop_id = downloader.validate_workshop_url(workshop_url)
    if not workshop_id:
        return jsonify({'error': 'Invalid Steam Workshop URL'}), 400
    
    # Auto-detect game ID if not provided
    if not game_id:
        detected_game_id, _ = detect_game_id_from_url(workshop_url)
        if not detected_game_id:
            return jsonify({'error': 'Game ID not provided and could not be auto-detected from URL'}), 400
        game_id = detected_game_id
        auto_detected = True
    else:
        auto_detected = False
    
    # Validate game ID
    if not downloader.validate_game_id(game_id):
        return jsonify({'error': 'Invalid Game ID'}), 400
    
    # Generate unique download ID
    download_id = f"{int(time.time())}_{game_id}_{workshop_id}"
    
    # Start download in background thread
    thread = threading.Thread(
        target=downloader.download_workshop_item,
        args=(game_id, workshop_id, download_id)
    )
    thread.daemon = True
    thread.start()
    
    download_threads[download_id] = thread
    
    return jsonify({
        'download_id': download_id,
        'message': 'Download started',
        'game_id': game_id,
        'workshop_id': workshop_id,
        'auto_detected': auto_detected
    })

@app.route('/api/status/<download_id>')
def get_download_status(download_id):
    """Get status of a download"""
    if download_id not in download_status:
        return jsonify({'error': 'Download not found'}), 404
    
    return jsonify(download_status[download_id])

@app.route('/api/downloads')
def list_downloads():
    """List all downloads"""
    return jsonify(download_status)

@app.route('/downloads/<path:filename>')
def download_file(filename):
    """Serve downloaded files"""
    return send_from_directory(DOWNLOAD_DIR, filename)

@app.route('/api/game-info')
def get_game_info():
    """Get common game information"""
    games = {
        '730': {'name': 'Counter-Strike: Global Offensive', 'type': 'game'},
        '440': {'name': 'Team Fortress 2', 'type': 'game'},
        '570': {'name': 'Dota 2', 'type': 'game'},
        '107410': {'name': 'Arma 3', 'type': 'game'},
        '252490': {'name': 'Rust', 'type': 'game'},
        '294100': {'name': 'RimWorld', 'type': 'game'},
        '108600': {'name': 'Project Zomboid', 'type': 'game'},
        '346110': {'name': 'Grounded', 'type': 'game'},
        '211820': {'name': 'Starbound', 'type': 'game'},
        '251570': {'name': '7 Days to Die', 'type': 'game'},
        '223250': {'name': 'The Forest', 'type': 'game'},
        '556450': {'name': 'Left 4 Dead 2', 'type': 'game'},
        '4000': {'name': 'Garry\'s Mod', 'type': 'game'},
        '550': {'name': 'Left 4 Dead', 'type': 'game'},
        '500': {'name': 'Portal 2', 'type': 'game'},
        '220': {'name': 'Half-Life 2', 'type': 'game'},
        '240': {'name': 'Counter-Strike: Source', 'type': 'game'},
        '300': {'name': 'Day of Defeat: Source', 'type': 'game'},
        '320': {'name': 'Half-Life 2: Deathmatch', 'type': 'game'},
        '340': {'name': 'Half-Life 2: Lost Coast', 'type': 'game'},
        '360': {'name': 'Half-Life Deathmatch: Source', 'type': 'game'},
        '380': {'name': 'Half-Life 2: Episode One', 'type': 'game'},
        '400': {'name': 'Portal', 'type': 'game'},
        '420': {'name': 'Half-Life 2: Episode Two', 'type': 'game'},
        '440': {'name': 'Team Fortress 2', 'type': 'game'},
        '500': {'name': 'Portal 2', 'type': 'game'},
        '550': {'name': 'Left 4 Dead', 'type': 'game'},
        '570': {'name': 'Dota 2', 'type': 'game'},
        '620': {'name': 'Portal 2', 'type': 'game'},
        '730': {'name': 'Counter-Strike: Global Offensive', 'type': 'game'},
        '252490': {'name': 'Rust', 'type': 'game'}
    }
    
    return jsonify(games)

@app.route('/api/detect-url', methods=['POST'])
def detect_url_info():
    """Detect game ID and workshop ID from a Steam Workshop URL"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        
        if not url:
            return jsonify({'error': 'URL is required'}), 400
        
        # Extract workshop ID from URL
        workshop_id = extract_workshop_id_from_url(url)
        
        if not workshop_id:
            return jsonify({'error': 'Invalid Steam Workshop URL - could not extract workshop ID'}), 400
        
        # Detect game ID from URL
        game_id, _ = detect_game_id_from_url(url)
        
        if not game_id:
            return jsonify({'error': 'Could not detect game ID from URL'}), 400
        
        # Find game info
        game_info = None
        for game_key, game_data in GAME_DATABASE.items():
            if game_data['app_id'] == game_id:
                game_info = {
                    'id': game_key,
                    'name': game_data['name'],
                    'app_id': game_data['app_id'],
                    'description': game_data['description']
                }
                break
        
        if not game_info:
            # Game ID detected but not in our database
            game_info = {
                'id': f'game_{game_id}',
                'name': f'Game {game_id}',
                'app_id': game_id,
                'description': 'Unknown game'
            }
        
        return jsonify({
            'success': True,
            'workshop_id': workshop_id,
            'game_id': game_id,
            'game_info': game_info,
            'url': url
        })
    
    except Exception as e:
        return jsonify({'error': f'Error processing URL: {str(e)}'}), 500

if __name__ == '__main__':
    # Make steamcmd executable
    os.chmod(STEAMCMD_PATH, 0o755)
    
    # Run the app
    app.run(host='0.0.0.0', port=8081, debug=True)