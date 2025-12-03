class EnhancedSteamWorkshopDownloader {
    constructor() {
        this.downloads = new Map();
        this.sessionId = null;
        this.sessionInfo = null;
        this.init();
    }

    init() {
        this.loadGames();
        this.loadSessionInfo();
        this.bindEvents();
        this.startStatusPolling();
        this.startSessionPolling();
    }

    bindEvents() {
        // Form submission
        document.getElementById('downloadForm').addEventListener('submit', (e) => {
            e.preventDefault();
            this.startDownload();
        });

        // Game selection change
        document.getElementById('gameId').addEventListener('change', (e) => {
            this.updateGameInfo(e.target.value);
        });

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

    async loadSessionInfo() {
        try {
            const response = await fetch('/api/session-info');
            const sessionData = await response.json();
            
            this.sessionId = sessionData.session_id;
            this.sessionInfo = sessionData;
            
            // Update UI
            document.getElementById('session-id').innerHTML = 
                `<i class="fas fa-fingerprint"></i> ${this.sessionId.substring(0, 8)}...`;
            document.getElementById('download-count').innerHTML = 
                `<i class="fas fa-download"></i> ${sessionData.total_downloads} downloads`;
            document.getElementById('total-downloads').textContent = sessionData.total_downloads;
            document.getElementById('session-age').textContent = this.formatDuration(sessionData.session_age);
            
        } catch (error) {
            console.error('Failed to load session info:', error);
            this.showToast('Failed to load session information', 'error');
        }
    }

    async loadGames() {
        try {
            const response = await fetch('/api/game-info');
            const games = await response.json();
            
            const select = document.getElementById('gameId');
            
            // Clear existing options
            select.innerHTML = '<option value="">Select a game...</option>';
            
            // Add games to select, highlighting GMod
            Object.entries(games).forEach(([id, info]) => {
                const option = document.createElement('option');
                option.value = id;
                option.textContent = `${info.name} (ID: ${id})${info.supports_gma ? ' 📦' : ''}`;
                if (info.supports_gma) {
                    option.setAttribute('data-gma', 'true');
                }
                select.appendChild(option);
            });
            
        } catch (error) {
            console.error('Failed to load games:', error);
            this.showToast('Failed to load game list', 'error');
        }
    }

    updateGameInfo(gameId) {
        const gameInfo = document.getElementById('gameInfo');
        const gmaSupport = document.getElementById('gmaSupport');
        
        if (!gameId) {
            gameInfo.style.display = 'none';
            return;
        }
        
        const option = document.querySelector(`#gameId option[value="${gameId}"]`);
        const supportsGMA = option && option.getAttribute('data-gma') === 'true';
        
        gameInfo.style.display = 'block';
        gameInfo.className = 'game-info ' + (supportsGMA ? 'gma-supported' : 'gma-not-supported');
        
        if (supportsGMA) {
            gmaSupport.innerHTML = '<i class="fas fa-archive"></i> This game supports GMA file extraction';
        } else {
            gmaSupport.innerHTML = '<i class="fas fa-info-circle"></i> This game downloads files directly';
        }
    }

    async startDownload() {
        const workshopUrl = document.getElementById('workshopUrl').value.trim();
        const gameId = document.getElementById('gameId').value;
        
        if (!workshopUrl || !gameId) {
            this.showToast('Please fill in all fields', 'error');
            return;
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
                this.downloads.set(result.download_id, result);
                this.updateStatusDisplay();
                this.updateSessionInfo();
                
                if (result.is_gmod) {
                    this.showToast('Download started! GMA files will be extracted automatically.', 'success');
                } else {
                    this.showToast('Download started successfully!', 'success');
                }
                
                // Clear form
                document.getElementById('downloadForm').reset();
                document.getElementById('gameInfo').style.display = 'none';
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
            this.downloads.clear();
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
        
        if (this.downloads.size === 0) {
            statusContainer.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-info-circle"></i>
                    <p>No downloads in progress. Start a download to see status here.</p>
                </div>
            `;
            return;
        }

        // Update status container with active downloads
        const activeDownloads = Array.from(this.downloads.entries()).filter(
            ([id, status]) => status.status === 'downloading' || status.status === 'extracting' || status.status === 'starting'
        );

        if (activeDownloads.length === 0) {
            statusContainer.innerHTML = `
                <div class="no-downloads">
                    <i class="fas fa-check-circle"></i>
                    <p>No active downloads.</p>
                </div>
            `;
        } else {
            statusContainer.innerHTML = activeDownloads.map(([id, status]) => {
                const isExtracting = status.status === 'extracting' || status.message.includes('Extracting');
                const statusClass = isExtracting ? 'extraction' : status.status;
                
                return `
                    <div class="status-item ${statusClass}">
                        <div class="status-header">
                            <div class="status-title">
                                Item ${status.workshop_id} (Game ${status.game_id})
                                ${status.extracted_files ? '<div class="gma-indicator"><i class="fas fa-archive"></i> GMA</div>' : ''}
                            </div>
                            <span class="status-badge ${isExtracting ? 'extracting' : status.status}">
                                ${isExtracting ? 'Extracting' : status.status}
                            </span>
                        </div>
                        <div class="status-message">${status.message}</div>
                        ${status.status === 'downloading' || status.status === 'extracting' ? `
                            <div class="progress-bar ${isExtracting ? 'extracting' : 'downloading'}">
                                <div class="progress-fill" style="width: ${status.progress}%"></div>
                                <div class="progress-text">${Math.round(status.progress)}%</div>
                            </div>
                        ` : ''}
                        ${isExtracting ? `
                            <div class="extraction-progress">
                                <div class="extraction-progress-bar" style="width: ${status.progress}%"></div>
                            </div>
                        ` : ''}
                        <div class="status-actions">
                            <button class="btn btn-secondary" onclick="app.showDetails('${id}')">
                                <i class="fas fa-info-circle"></i> Details
                            </button>
                        </div>
                    </div>
                `;
            }).join('');
        }

        // Update downloads list
        this.updateDownloadsList();
    }

    updateDownloadsList() {
        const downloadsList = document.getElementById('downloadsList');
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
            downloadsList.innerHTML = completedDownloads.map(([id, status]) => {
                const hasExtraction = status.extracted_files && status.extracted_files.length > 0;
                
                return `
                    <div class="download-item ${hasExtraction ? 'has-extraction' : ''}">
                        ${hasExtraction ? '<div class="extraction-badge">GMA Extracted</div>' : ''}
                        <div class="download-info">
                            <h4>Item ${status.workshop_id}</h4>
                            <p>Game ID: ${status.game_id} | Status: ${status.status}</p>
                            ${hasExtraction ? `<p><i class="fas fa-archive"></i> ${status.extracted_files.length} files extracted</p>` : ''}
                            ${status.end_time ? `
                                <p>Completed: ${new Date(status.end_time * 1000).toLocaleString()}</p>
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
                `;
            }).join('');
        }
    }

    showDetails(downloadId) {
        const download = this.downloads.get(downloadId);
        if (!download) return;

        const modal = document.getElementById('downloadModal');
        const modalBody = document.getElementById('modalBody');
        
        let content = `
            <div class="modal-section">
                <h4>Download Information</h4>
                <p><strong>Download ID:</strong> ${downloadId}</p>
                <p><strong>Game ID:</strong> ${download.game_id}</p>
                <p><strong>Workshop ID:</strong> ${download.workshop_id}</p>
                <p><strong>Status:</strong> ${download.status}</p>
                <p><strong>Message:</strong> ${download.message}</p>
            </div>
        `;

        if (download.start_time) {
            content += `
                <div class="modal-section">
                    <h4>Timing</h4>
                    <p><strong>Started:</strong> ${new Date(download.start_time * 1000).toLocaleString()}</p>
                `;
            
            if (download.end_time) {
                const duration = download.end_time - download.start_time;
                content += `<p><strong>Completed:</strong> ${new Date(download.end_time * 1000).toLocaleString()}</p>`;
                content += `<p><strong>Duration:</strong> ${Math.round(duration)} seconds</p>`;
            }
            
            content += `</div>`;
        }

        if (download.files && download.files.length > 0) {
            content += `
                <div class="modal-section">
                    <h4>Downloaded Files (${download.files.length})</h4>
                    <div class="file-list">
                        ${download.files.map(file => `
                            <div class="file-item">
                                <span class="file-path">${file}</span>
                                <span class="file-action">
                                    <button class="btn btn-secondary btn-sm" onclick="app.downloadFile('${downloadId}', '${file}')">
                                        <i class="fas fa-download"></i>
                                    </button>
                                </span>
                            </div>
                        `).join('')}
                    </div>
                </div>
            `;
        }

        if (download.extracted_files && download.extracted_files.length > 0) {
            content += `
                <div class="modal-section">
                    <h4>Extracted GMA Files (${download.extracted_files.length})</h4>
                    <div class="file-list">
                        ${download.extracted_files.map(file => `
                            <div class="file-item">
                                <span class="file-path">${file}</span>
                                <span class="file-action">
                                    <button class="btn btn-primary btn-sm" onclick="app.downloadExtractedFile('${downloadId}', '${file}')">
                                        <i class="fas fa-file-archive"></i> Download
                                    </button>
                                </span>
                            </div>
                        `).join('')}
                    </div>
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

        // Open first file in new tab as example
        const firstFile = download.files[0];
        const downloadUrl = `/downloads/${firstFile}`;
        window.open(downloadUrl, '_blank');
        this.showToast('Opening file browser...', 'info');
    }

    downloadFile(downloadId, filePath) {
        const downloadUrl = `/downloads/${filePath}`;
        window.open(downloadUrl, '_blank');
    }

    downloadExtractedFile(downloadId, filePath) {
        const downloadUrl = `/downloads/extracted/${downloadId.split('_')[2]}/${filePath}`;
        window.open(downloadUrl, '_blank');
    }

    async updateSessionInfo() {
        try {
            const response = await fetch('/api/session-info');
            const sessionData = await response.json();
            
            document.getElementById('download-count').innerHTML = 
                `<i class="fas fa-download"></i> ${sessionData.total_downloads} downloads`;
            document.getElementById('total-downloads').textContent = sessionData.total_downloads;
            document.getElementById('session-age').textContent = this.formatDuration(sessionData.session_age);
        } catch (error) {
            console.error('Failed to update session info:', error);
        }
    }

    startSessionPolling() {
        // Update session info every 30 seconds
        setInterval(() => {
            this.updateSessionInfo();
        }, 30000);
    }

    startStatusPolling() {
        // Fetch status immediately
        this.fetchDownloadStatus();
        
        // Then poll every 2 seconds for active downloads
        setInterval(() => {
            const hasActiveDownloads = Array.from(this.downloads.values()).some(
                status => status.status === 'downloading' || status.status === 'extracting'
            );
            
            if (hasActiveDownloads) {
                this.fetchDownloadStatus();
            }
        }, 2000);
        
        // Always poll every 10 seconds to check for new downloads
        setInterval(() => {
            this.fetchDownloadStatus();
        }, 10000);
    }

    formatDuration(durationString) {
        // Parse duration string like "0:12:34.567890"
        const match = durationString.match(/(\d+):(\d+):(\d+)/);
        if (match) {
            const hours = parseInt(match[1]);
            const minutes = parseInt(match[2]);
            
            if (hours > 0) {
                return `${hours}h ${minutes}m ago`;
            } else {
                return `${minutes}m ago`;
            }
        }
        return 'Just now';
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
}

// Initialize the enhanced app when DOM is ready
document.addEventListener('DOMContentLoaded', () => {
    window.app = new EnhancedSteamWorkshopDownloader();
});