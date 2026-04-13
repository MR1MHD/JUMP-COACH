# JumpCoach

A personal AI shooting coach application for basketball players to improve their free-throw form with real-time audio feedback.

---

## Overview

JumpCoach is a mobile app that analyzes basketball shooting form using computer vision and provides instant coaching feedback. Users upload a baseline video of their best shooting form, then receive real-time audio guidance during live practice sessions to help them maintain consistent technique.

### How It Works

1. **Baseline Creation** — User uploads a video of their best free-throw form
2. **ML Analysis** — Backend extracts pose data and creates an ideal shooting model
3. **Live Coaching** — App streams live video to backend via WebRTC
4. **Real-Time Feedback** — Backend detects form deviations and sends audio coaching cues
5. **Session Summary** — User receives performance scores and metrics

---

## Key Features

- **Real-Time Audio Feedback** — Hands-free coaching cues during shooting
- **Computer Vision Analysis** — MediaPipe pose estimation for frame-by-frame analysis
- **Baseline Comparison** — Every shot compared against user's ideal form
- **Performance Metrics** — Tracks elbow alignment, knee bend, wrist position, follow-through, and foot orientation
- **Session Scoring** — Color-coded performance scores (green/orange/red)
- **Progress Tracking** — Monitor improvement across multiple sessions

---

## Technology Stack

### Frontend
- React Native + Expo
- WebRTC (aiortc)
- Firebase (Auth, Firestore, Storage)
- Text-to-Speech (TTS)

### Backend
- FastAPI + Uvicorn
- Google MediaPipe v0.10.14
- OpenCV
- NumPy / SciPy
- FFmpeg
- SQLite

### Infrastructure
- Microsoft Azure (Canada Central)
- Firebase
- Docker

---

## Installation & Setup

### Frontend
```bash
cd JumpCoachApp
npm install
npm start
```

### Backend
```bash
cd JumpCoach-ML
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

---

## Metrics Tracked

| Metric | Description | Deviation Threshold |
|--------|-------------|-------------------|
| Elbow Alignment | Shooting arm angle and position | > 10° |
| Knee Bend | Both legs flexion for balance | > 12° |
| Wrist Position | Position relative to shoulder | > 0.04 |
| Follow-Through | Arm extension at release | By angle/position |
| Foot Orientation | Shooting foot pointing direction | > 10° |

---

## Session Scoring

After each session, users receive performance scores:
- **Overall Score** — Average of all metrics
- **Shot Accuracy** — How closely shots match baseline
- **Elbow Alignment** — Consistency of shooting arm position
- **Follow-Through** — Form consistency at release

Scores are color-coded:
- 🟢 80%+ = Excellent
- 🟠 60-79% = Good
- 🔴 <60% = Needs improvement

---

## API Endpoints

**Baseline**
- `POST /baseline/upload` — Upload baseline video
- `GET /baseline/{user_id}` — Retrieve baseline model

**Session**
- `POST /session/start` — Start live coaching session
- `POST /session/end` — End session and get summary
- `GET /sessions/{user_id}` — Session history

**Auth**
- `POST /auth/signup` — Create account
- `POST /auth/login` — User login

---

## Deployment

Backend deployed on Microsoft Azure:
```
https://jumpcoach-api.canadacentral.cloudapp.azure.com
```

Local development: `http://localhost:8000`

---

## Version

Current: `1.0.2`
Platform: `Android`
