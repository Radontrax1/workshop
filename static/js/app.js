class SteamWorkshopDownloader {
    constructor() {
        this.downloads = new Map();
        this.init();
    }

    init() {
        this.loadGames();
        this.bindEvents();
        this.startStatusPolling();
    }

    bindEvents() {
        // Form submission
        document.getElementById('downloadForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.startDownload();
        });

        // Custom game ID toggle
        const toggleBtn = document.getElementById('toggleCustomGame');
        const customInput = document.getElementById('customGameId');
        const gameSelect = document.getElementById('gameId');

        if (toggleBtn) {
            toggleBtn.addEventListener('click', () => {
                if (customInput.style.display === 'none') {
                    customInput.style.display = 'block';
                    gameSelect.style.display = 'none';
                    toggleBtn.textContent = 'Use Select';
                    customInput.required = true;
                    gameSelect.required = false;
                } else {
                    customInput.style.display = 'none';
                    gameSelect.style.display = 'block';
                    toggleBtn.textContent = 'Use Custom ID';
                    customInput.required = false;
                    gameSelect.required = true;
                }
            });
        }

        // Modal close
        document.querySelector('.close').addEventListener('click', () => {
            this.closeModal();
        });

        window.addEventListener('click', (e) => {
            if (e.target === document.getElementById('downloadModal')) {
                this.closeModal();
            }
        });
    }

    async loadGames() {
        try {
            const response = await fetch('/api/game-info');
            const games = await response.json();
            
            const select = document.getElementById('gameId');
            const toggleBtn = document.getElementById('toggleCustomGame');
            
            // Clear existing options
            select.innerHTML = '<option value="">Select a game...</option>';
            
            // Add games to select
            Object.entries(games).forEach(([id, info]) => {
                const option = document.createElement('option');
                option.value = id;
                option.textContent = `${info.name} (ID: ${id})`;
                select.appendChild(option);
            });
            
            // Show custom game ID toggle
            if (toggleBtn) {
                toggleBtn.style.display = 'inline-block';
            }
        } catch (error) {
            console.error('Failed to load games:', error);
            this.showToast('Failed to load game list', 'error');
        }
    }

    async startDownload() {
        const workshopUrl = document.getElementById('workshopUrl').value.trim();
        let gameId;
        
        // Check if using custom game ID
        const customInput = document.getElementById('customGameId');
        if (customInput.style.display !== 'none' && customInput.value.trim()) {
            gameId = customInput.value.trim();
        } else {
            gameId = document.getElementById('gameId').value;
        }

        if (!workshopUrl) {
            this.showToast('Please enter a workshop URL', 'error');
            return;
        }

        // Auto-detect game ID if not provided
        if (!gameId) {
            this.showToast('Auto-detecting game from URL...', 'info');
            try {
                const detectResponse = await fetch('/api/detect-url', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify({
                        url: workshopUrl
                    })
                });

                const detectResult = await detectResponse.json();

                if (detectResponse.ok && detectResult.success) {
                    gameId = detectResult.game_id;
                    this.showToast(`Auto-detected: ${detectResult.game_info.name}`, 'success');
                    
                    // Update the form to show detected game
                    const select = document.getElementById('gameId');
                    if (select) {
                        select.value = detectResult.game_info.id;
                    }
                } else {
                    this.showToast(detectResult.error || 'Could not auto-detect game. Please select manually.', 'error');
                    return;
                }
            } catch (error) {
                console.error('Detection error:', error);
                this.showToast('Failed to auto-detect game. Please select manually.', 'error');
                return;
            }
        }

        try {
            const response = await fetch('/api/download', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    workshop_url: workshopUrl,
                    game_id: gameId
                })
            });

            const result = await response.json();

            if (response.ok) {
                const message = result.auto_detected ? 
                    'Download started successfully! (Game auto-detected)' : 
                    'Download started successfully!';
                this.showToast(message, 'success');
                this.downloads.set(result.download_id, result);
                this.updateStatusDisplay();
                
                // Clear URL but keep game selection for future downloads
                document.getElementById('workshopUrl').value = '';
            } else {
                this.showToast(result.error || 'Failed to start download', 'error');
            }
        } catch (error) {
            console.error('Download error:', error);
            this.showToast('Failed to start download', 'error');
        }
    }

    async fetchDownloadStatus() {
        try {
            const response = await fetch('/api/downloads');
            const downloads = await response.json();
            
            // Update local downloads map
            Object.entries(downloads).forEach(([id, status]) => {
                this.downloads.set(id, status);
            });
            
            this.updateStatusDisplay();
        } catch (error) {
            console.error('Failed to fetch status:', error);
        }
    }

    updateStatusDisplay() {
        const statusContainer = document.getElementById('statusContainer');
        const downloadsList = document.getElementById('downloadsList');
        
        if (this.downloads.size === 0) {
            statusContainer.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-info-circle"></i>
                    <p>No downloads in progress. Start a download to see status here.</p>
                </div>
            `;
            
            downloadsList.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-folder"></i>
                    <p>No downloads completed yet.</p>
                </div>
            `;
            return;
        }

        // Update status container
        const activeDownloads = Array.from(this.downloads.entries()).filter(
            ([id, status]) => status.status === 'downloading' || status.status === 'starting'
        );

        if (activeDownloads.length === 0) {
            statusContainer.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-check-circle"></i>
                    <p>No active downloads.</p>
                </div>
            `;
        } else {
            statusContainer.innerHTML = activeDownloads.map(([id, status]) => `
                <div class="status-item ${status.status}">
                    <div class="status-header">
                        <div class="status-title">
                            Item ${status.workshop_id} (Game ${status.game_id})
                        </div>
                        <span class="status-badge ${status.status}">
                            ${status.status}
                        </span>
                    </div>
                    <div class="status-message">${status.message}</div>
                    ${status.status === 'downloading' ? `
                        <div class="progress-bar">
                            <div class="progress-fill" style="width: ${status.progress}%"></div>
                        </div>
                        <div style="font-size: 0.9em; color: #666;">
                            ${Math.round(status.progress)}% complete
                        </div>
                    ` : ''}
                    <div class="status-actions">
                        <button class="btn btn-secondary" onclick="app.showDetails('${id}')">
                            <i class="fas fa-info-circle"></i> Details
                        </button>
                    </div>
                </div>
            `).join('');
        }

        // Update downloads list and check for newly completed downloads
        const completedDownloads = Array.from(this.downloads.entries()).filter(
            ([id, status]) => status.status === 'completed' || status.status === 'error'
        );

        if (completedDownloads.length === 0) {
            downloadsList.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-folder"></i>
                    <p>No downloads completed yet.</p>
                </div>
            `;
        } else {
            // Check for newly completed downloads and trigger auto-download
            completedDownloads.forEach(([id, status]) => {
                if (status.status === 'completed' && status.files && status.files.length > 0) {
                    // Check if this is a newly completed download (not auto-downloaded yet)
                    if (!status.auto_downloaded) {
                        status.auto_downloaded = true;
                        this.autoDownloadFiles(id, status);
                    }
                }
            });

            downloadsList.innerHTML = completedDownloads.map(([id, status]) => `
                <div class="download-item">
                    <div class="download-info">
                        <h4>Item ${status.workshop_id}</h4>
                        <p>Game ID: ${status.game_id} | Status: ${status.status}</p>
                        ${status.end_time ? `
                            <p>Completed: ${new Date(status.end_time * 1000).toLocaleString()}</p>
                        ` : ''}
                        ${status.auto_downloaded ? `
                            <p><i class="fas fa-check-circle" style="color: green;"></i> Auto-downloaded</p>
                        ` : ''}
                    </div>
                    <div class="download-actions">
                        <button class="btn btn-secondary" onclick="app.showDetails('${id}')">
                            <i class="fas fa-info-circle"></i> Details
                        </button>
                        ${status.files && status.files.length > 0 ? `
                            <button class="btn btn-success" onclick="app.downloadFiles('${id}')">
                                <i class="fas fa-download"></i> Files
                            </button>
                        ` : ''}
                    </div>
                </div>
            `).join('');
        }
    }

    showDetails(downloadId) {
        const download = this.downloads.get(downloadId);
        if (!download) return;

        const modal = document.getElementById('downloadModal');
        const modalBody = document.getElementById('modalBody');
        
        let content = `
            <p><strong>Download ID:</strong> ${downloadId}</p>
            <p><strong>Game ID:</strong> ${download.game_id}</p>
            <p><strong>Workshop ID:</strong> ${download.workshop_id}</p>
            <p><strong>Status:</strong> ${download.status}</p>
            <p><strong>Message:</strong> ${download.message}</p>
        `;

        if (download.start_time) {
            content += `<p><strong>Started:</strong> ${new Date(download.start_time * 1000).toLocaleString()}</p>`;
        }

        if (download.end_time) {
            const duration = download.end_time - download.start_time;
            content += `<p><strong>Completed:</strong> ${new Date(download.end_time * 1000).toLocaleString()}</p>`;
            content += `<p><strong>Duration:</strong> ${Math.round(duration)} seconds</p>`;
        }

        if (download.files && download.files.length > 0) {
            content += `
                <h4>Downloaded Files:</h4>
                <div class="file-list">
                    ${download.files.map(file => `
                        <div class="file-item">${file}</div>
                    `).join('')}
                </div>
            `;
        }

        modalBody.innerHTML = content;
        modal.style.display = 'block';
    }

    downloadFiles(downloadId) {
        const download = this.downloads.get(downloadId);
        if (!download || !download.files || download.files.length === 0) {
            this.showToast('No files available for download', 'error');
            return;
        }

        // Create a zip download link or individual file links
        const gameDir = `game_${download.game_id}`;
        const firstFile = download.files[0];
        const downloadUrl = `/downloads/${gameDir}/${firstFile}`;
        
        // Open first file in new tab
        window.open(downloadUrl, '_blank');
        this.showToast('Opening file browser...', 'info');
    }

    autoDownloadFiles(downloadId, download) {
        // Automatically download files when extraction is complete
        if (!download || !download.files || download.files.length === 0) {
            return;
        }

        // Show notification that auto-download is starting
        this.showToast(`Auto-downloading files for item ${download.workshop_id}...`, 'info');

        // Download all files sequentially
        const gameDir = `game_${download.game_id}`;
        download.files.forEach((file, index) => {
            setTimeout(() => {
                const downloadUrl = `/downloads/${gameDir}/${file}`;
                
                // Create a temporary link element to trigger download
                const link = document.createElement('a');
                link.href = downloadUrl;
                link.download = file; // Set the download attribute to suggest filename
                link.style.display = 'none';
                document.body.appendChild(link);
                link.click();
                document.body.removeChild(link);
                
                // Show completion message for last file
                if (index === download.files.length - 1) {
                    setTimeout(() => {
                        this.showToast(`Auto-download complete! Downloaded ${download.files.length} files.`, 'success');
                    }, 1000);
                }
            }, index * 500); // Small delay between downloads to avoid overwhelming the browser
        });
    }

    closeModal() {
        document.getElementById('downloadModal').style.display = 'none';
    }

    showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.textContent = message;
        document.body.appendChild(toast);

        setTimeout(() => {
            toast.remove();
        }, 3000);
    }

    startStatusPolling() {
        // Fetch status immediately
        this.fetchDownloadStatus();
        
        // Then poll every 2 seconds
        setInterval(() => {
            this.fetchDownloadStatus();
        }, 2000);
    }
}

// Initialize the app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new SteamWorkshopDownloader();
});

// Utility functions for common games
const commonGames = {
    'csgo': '730',
    'tf2': '440',
    'dota2': '570',
    'gmod': '4000',
    'rust': '252490',
    'arma3': '107410',
    'rimworld': '294100',
    'projectzomboid': '108600'
};

// Auto-detect game ID from workshop URL
function detectGameFromUrl(url) {
    // This would require additional API calls to Steam
    // For now, user must manually select game
    return null;
}