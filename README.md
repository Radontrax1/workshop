# Steam Workshop Downloader

A web-based Steam Workshop downloader that uses steamcmd to download workshop content directly from Steam servers.

## Features

- 🎮 **Web Interface**: Easy-to-use web interface for downloading workshop items
- ⚡ **Real-time Status**: Live download progress tracking
- 📁 **File Management**: Browse downloaded files through the web interface
- 🎯 **Game Support**: Supports all Steam games with workshop content
- 🔒 **Anonymous Login**: Uses anonymous steamcmd login (no Steam account required)
- 📱 **Responsive Design**: Works on desktop and mobile devices

## Supported Games

This downloader supports any Steam game with workshop content, including:
- Counter-Strike: Global Offensive (730)
- Team Fortress 2 (440)
- Dota 2 (570)
- Garry's Mod (4000)
- Rust (252490)
- Arma 3 (107410)
- RimWorld (294100)
- Project Zomboid (108600)
- And many more!

## Requirements

- Linux (tested on Debian/Ubuntu)
- Python 3.7+
- steamcmd (automatically downloaded)
- Internet connection

## Installation

### Method 1: Clone and Run (Recommended)

1. **Clone the repository:**
```bash
git clone https://github.com/your-repo/steam-workshop-downloader.git
cd steam-workshop-downloader
```

2. **Install dependencies:**
```bash
# Install system dependencies
sudo apt-get update
sudo apt-get install python3 python3-pip lib32gcc-s1 curl wget

# Install Python dependencies
pip3 install -r requirements.txt
```

3. **Run the application:**
```bash
python3 app.py
```

4. **Access the web interface:**
Open your browser and go to `http://localhost:5000`

### Method 2: Manual Setup

1. **Create project directory:**
```bash
mkdir steam-workshop-downloader
cd steam-workshop-downloader
```

2. **Download steamcmd:**
```bash
curl -sqL "https://steamcdn-a.akamaihd.net/client/installer/steamcmd_linux.tar.gz" | tar zxvf -
chmod +x steamcmd.sh
```

3. **Install Python dependencies:**
```bash
pip3 install flask flask-cors requests
```

4. **Download the application files:**
- Copy `app.py`, `templates/`, and `static/` directories to your project

5. **Run the application:**
```bash
python3 app.py
```

## Usage

### Using the Web Interface

1. **Open the web interface** at `http://localhost:5000`

2. **Enter Workshop URL:**
   - Go to Steam Workshop
   - Find the mod/item you want to download
   - Copy the full URL (e.g., `https://steamcommunity.com/sharedfiles/filedetails/?id=123456789`)

3. **Select Game:**
   - Choose from the dropdown list of common games
   - Or enter a custom Game ID

4. **Start Download:**
   - Click "Start Download"
   - Monitor progress in real-time
   - Downloaded files will be available in the `static/downloads/` directory

### Finding Game IDs

You can find Steam Game IDs using:
- [SteamDB](https://steamdb.info/) - Search for your game
- The app includes a dropdown with common games

## Directory Structure

```
steam-workshop-downloader/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── steamcmd.sh           # SteamCMD executable (auto-downloaded)
├── templates/
│   └── index.html        # Web interface template
├── static/
│   ├── css/
│   │   └── style.css     # Stylesheet
│   ├── js/
│   │   └── app.js        # Frontend JavaScript
│   └── downloads/        # Downloaded workshop files
└── linux32/              # SteamCMD binaries
```

## API Endpoints

### Start Download
```
POST /api/download
{
    "workshop_url": "https://steamcommunity.com/sharedfiles/filedetails/?id=123456789",
    "game_id": "730"
}
```

### Get Download Status
```
GET /api/status/{download_id}
```

### List All Downloads
```
GET /api/downloads
```

### Get Game Information
```
GET /api/game-info
```

## Configuration

### Default Settings
- **Port**: 5000
- **Download Directory**: `static/downloads/`
- **SteamCMD Path**: `steamcmd.sh` (auto-downloaded)

### Custom Configuration
You can modify settings in `app.py`:
```python
# Configuration
DOWNLOAD_DIR = os.path.join(os.path.dirname(__file__), 'static', 'downloads')
STEAMCMD_PATH = os.path.join(os.path.dirname(__file__), 'steamcmd.sh')
```

## Troubleshooting

### Common Issues

1. **steamcmd not found:**
   - Ensure steamcmd was downloaded correctly
   - Check permissions: `chmod +x steamcmd.sh`

2. **Permission denied:**
   - Run with appropriate permissions
   - Check download directory permissions

3. **Download fails:**
   - Verify the workshop URL is correct
   - Check if the game ID is valid
   - Ensure internet connection is stable

4. **32-bit libraries missing:**
   ```bash
   sudo apt-get install lib32gcc-s1
   ```

### Logs

Check the console output for detailed error messages. The application logs steamcmd output and errors.

## Security Notes

- The application uses anonymous steamcmd login (no Steam account required)
- Downloads are stored locally only
- No personal data is collected or transmitted
- Consider running behind a firewall for public deployments

## Performance

- Downloads run in background threads
- Multiple concurrent downloads supported
- Progress tracking updates every 2 seconds
- Large workshop items may take time to download

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Support

- **Issues**: Report bugs on GitHub Issues
- **Documentation**: Check this README and inline comments
- **SteamCMD**: [Official SteamCMD Documentation](https://developer.valvesoftware.com/wiki/SteamCMD)

## Changelog

### v1.0.0
- Initial release
- Web interface for workshop downloads
- Real-time progress tracking
- Multi-game support
- File browser functionality

---

**Disclaimer**: This tool is for educational and personal use only. Respect Steam's terms of service and content creators' rights.