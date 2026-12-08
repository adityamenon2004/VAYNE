# VAYNE — High-Fidelity Desktop Music Player

<div align="center">
  <img src="src/assets/brand/vayne-icon.svg" width="128" height="128" alt="VAYNE Logo" />
  <h1>VAYNE</h1>
  <p><strong>A complete, modern desktop music application for Windows and macOS.</strong></p>
  <p>Built with Electron, React, TypeScript, and Tailwind CSS — streaming playback, synced lyrics, local library management, and native desktop integrations.</p>
</div>

---

## 🌟 Overview

**VAYNE** is a native desktop music application engineered with **Electron**, **React 18**, **TypeScript**, **Vite**, and **Tailwind CSS**. It combines uninterrupted streaming from YouTube Music's global catalog with deep audio processing, millisecond-accurate synchronized lyrics, Spotify playlist importing, offline downloads with metadata tagging, real-time listening rooms, and native operating system integration (Windows SMTC & macOS App Menus).

---

## ✨ Features

### 🎵 1. Music Streaming & Catalog Engine
- **YouTube Music Integration**: Direct, high-speed streaming with adaptive format negotiation (WebM/Opus, M4A/AAC).
- **Proof of Origin (BotGuard / PO-Token)**: Embedded background token engine guaranteeing continuous playback without IP rate limits or stream drops.
- **Local Stream Proxy**: Internal HTTP streaming bridge resolving CORS and range-request buffering.
- **Search & Exploration**: Instant real-time search suggestions, charts, artist discographies, album exploration, and mood mixes.
- **Intelligent Autoplay**: Seamless continuation queue powered by algorithmic similarity, preventing random interruptions.

### 🎛️ 2. Advanced Audio Playback Engine
- **High-Fidelity Audio Pipeline**: Web Audio API integration with custom 10-band equalizer.
- **Volume Leveling (ReplayGain)**: EBU R128 loudness normalization across differing stream sources.
- **Crossfade & Gapless Transition**: Smooth transitions between consecutive tracks.
- **Spatial Audio & Cover Glow**: Dynamic ambient backgrounds dynamically extracted from album artwork palette.
- **Visualizer Engine**: Real-time FFT audio visualizer reacting to playback frequencies.

### 🎤 3. Multi-Source Synchronized Lyrics
- **LRCLIB & Timed Lyrics**: Millisecond-accurate line-by-line synchronized lyrics lookup with fallback scraping.
- **Word-by-Word Karaoke Motion**: Sub-word kinetic typography highlighting text dynamically with audio progression.
- **Linguistic Romanization**: Real-time phonetic transliteration for Asian scripts (Japanese Romaji, Mandarin Pinyin, Korean Hangul).
- **Manual Lyrics Search & Offset**: Manual override and ±250ms fine-tuning timing offset controls.

### 📥 4. Spotify Playlist Import
- **Public URL Extraction**: Directly paste Spotify playlist links or IDs without requiring Spotify Premium credentials.
- **Fuzzy Song Matching Engine**: Multi-stage Levenshtein distance, duration reconciliation, and release type normalization.
- **Batch Import**: Progress tracker with automatic fallback for regional variants.

### 💾 5. Local Library & Offline Downloads
- **Local Music Library**: Scans local folders, indexes FLAC, MP3, M4A, Opus, WAV, and extracts embedded ID3/Vorbis/MP4 tags and artwork via custom `localart://` protocol.
- **Audio File Downloads**: Save tracks directly to disk for offline listening with full cover art and metadata tagging (M4A atom tagging).
- **Export to OS Music Library**: Automatically mirror compatible downloads into the system Music library directory.

### 🪟 6. Desktop Integration & Mini-Player (PiP)
- **Windows System Media Transport Controls (SMTC)**: Native C# media helper (`VayneMedia.exe`) integrating with Windows lock screen, media flyouts, and physical media keys.
- **Windows Taskbar Thumbbar**: Interactive playback controls on hover over taskbar thumbnail (Previous, Play/Pause, Next).
- **Floating Picture-in-Picture (PiP)**: Dedicated borderless always-on-top compact miniplayer with volume, seek, and track switching in live two-way IPC sync with main window.
- **Native Window Frame**: Windows frameless chrome controls (minimize, maximize, close) with native hit-testing.
- **macOS Integration**: Native application menu bar, Dock integration, and media shortcuts.

### 👥 7. Listening Rooms & Cloud Sync
- **Real-Time Sync**: Synchronized group listening powered by Supabase Realtime websocket channels.
- **Latency Compensation**: Host play/pause and seek state broadcasts synchronized across all room participants.
- **Guest & Account Modes**: Works immediately out-of-the-box in guest mode with local persistence, with optional cloud backup sync.

---

## 📦 Project Deliverables

| Deliverable | Location | Description |
| :--- | :--- | :--- |
| **Windows Installer** | `release/VAYNE-Setup.exe` | Complete NSIS installer with file associations, Start Menu shortcuts, and protocol registration |
| **Portable Windows Build** | `release/VAYNE-Portable.exe` | Standalone portable executable requiring no installation |
| **Unpacked Application** | `release/win-unpacked/VAYNE.exe` | Unpacked desktop directory ready for execution or debugging |
| **VAYNE Media Helper** | `dist-electron/VayneMedia.exe` | Compiled C# SMTC helper for Windows media flyout and lock screen |
| **Brand Assets & Icons** | `src/assets/brand/`, `build/` | Custom vector SVG logos, 512px icon master, Windows `.ico`, and macOS `.icns` |
| **Source Code** | Entire repository root | Full source code and automated test suite (`npm test`) |

---

## 🛠️ Development & Build Guide

### Prerequisites
- **Node.js**: v20+ or v22+ (tested on v26)
- **npm**: v10+ or v11+
- **Windows**: Windows 10/11 (for building Windows binaries; C# compiler `csc.exe` is pre-installed)
- **macOS**: macOS 13+ (for building macOS `.dmg` and `.app`)

### 1. Clone and Install Dependencies
```bash
git clone https://github.com/adityamenon2004/VAYNE.git
cd VAYNE
npm install
```

### 2. Run in Development Mode
Starts the Vite dev server and launches Electron with live hot-reload:
```bash
npm run dev
```

### 3. Run Quality & Test Suite
Runs the automated unit and integration tests across stores, migrations, audio formats, lyrics engines, and desktop integrations:
```bash
npm test
```
To run TypeScript type checks:
```bash
npm run typecheck
```

### 4. Build Production Binaries
Compiles Electron main/preload scripts, C# SMTC helper, and Vite renderer assets:
```bash
npm run build
```

### 5. Package Windows Applications
Creates `VAYNE-Setup.exe` and `VAYNE-Portable.exe` in `release/`:
```bash
npm run dist:win
```

### 6. Package macOS Applications (On macOS)
```bash
npm run dist:mac
```

---

## ⚙️ Configuration & Environment Variables

Create a `.env` file in the root directory (optional, see `.env.example`):

```ini
# Supabase Configuration (Optional - without these, VAYNE runs in offline/guest mode)
VAYNE_SUPABASE_URL=https://your-project-ref.supabase.co
VAYNE_SUPABASE_KEY=your-supabase-publishable-key

# Single Instance Lock (Set to 1 to allow multiple instances for testing)
VAYNE_ALLOW_MULTI=0
```

---

## 🎨 Branding Architecture

The VAYNE visual identity includes:
- **VAYNE Mark (`vayne-logo.svg`)**: Crisp geometric two-part monogram.
- **VAYNE App Icon (`vayne-icon.svg`, `icon.ico`, `icon.png`, `icon.icns`)**: High-resolution dark squircle tile.
- **VAYNE Wordmark (`vayne-Text.svg`)**: Clean, geometric typography designed for the top navigation bar, onboarding, and settings screens.
- **Intro Cinematic Animation (`index.html`)**: Interactive SVG intro animation displaying the brand mark and letter-by-letter reveal.

---

## 📄 License & Attribution

This project is licensed under the **GNU General Public License v3.0 (GPL-3.0)** (see [LICENSE](LICENSE) and [NOTICE](NOTICE)).
Adapted from ByTune (Copyright (C) 2026 Rishiteja Thabeti) with VAYNE branding and identity.
