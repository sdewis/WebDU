# WebDU (Web Disk Usage)

A modern, interactive web-based disk usage analyzer for Linux. WebDU provides a sleek dashboard to visualize storage distribution, filter by file types, and manage large files directly from your browser.

## Features

- **Interactive Dashboard:** High-level overview of disk usage with real-time progress tracking.
- **Smart Filtering:** Instant client-side filtering by extension, file size range, and modification date.
- **Extension Groups:** One-click filtering for Videos, Audio, Images, Documents, and more.
- **File Management:** Move files to trash or permanently delete them with multi-select support.
- **OS Integration:** Open files and folders directly in your OS from the web interface.
- **Persistent Service:** Background manager ensures the analysis engine is ready when you need it.
- **Filesystem Launcher:** A standalone HTML launcher that works without terminal interaction.

## Quick Start

1. **Launch the Controller:** Open `webdu_launcher.html` in your browser.
2. **Start Analysis:** Click "Start Analysis Server" to begin scanning your target path.
3. **Analyze:** Explore your storage via the interactive dashboard at `http://127.0.0.1:8777`.

## Technical Stack

- **Backend:** Python, FastAPI, Uvicorn
- **Frontend:** HTML5, Bootstrap 5, Chart.js
- **Environment:** Managed via `uv`

## Project Tags
#DiskUsage #StorageAnalyzer #LinuxTools #WebDashboard #Python #FastAPI #StorageManagement
