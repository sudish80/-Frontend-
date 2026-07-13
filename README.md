# 3D Login App

A futuristic 3D authentication page built with Three.js and a Flask backend.

## Features

- **3D Scene** — Interactive torus knot, floating orbs, particles, and rings
- **Email/Password Auth** — Sign up, sign in, forgot password
- **Social Login** — Google, GitHub, Microsoft (Azure), Twitter/X, Discord, Apple
- **Glassmorphism UI** — Blurred card overlay with gradient accents
- **SQLite Database** — User and OAuth account storage
- **JWT Tokens** — Secure session management

## Setup

### Backend

```bash
cd backend
pip install -r requirements.txt
python app.py
```

The server runs on `http://localhost:5000`.

### Social Login

To enable OAuth providers, copy `.env.example` to `.env` and fill in credentials:

```bash
cp backend/.env.example backend/.env
```

Then register OAuth apps at each provider's developer console with callback URL:
`http://localhost:5000/auth/<provider>/callback`

## Tech Stack

- **Frontend:** Three.js, HTML/CSS/JS (vanilla)
- **Backend:** Flask, SQLite, Authlib
- **Auth:** JWT, bcrypt, OAuth 2.0 / OpenID Connect

## Project Structure

```
/
├── index.html          3D login page
├── dashboard.html      Post-login dashboard
└── backend/
    ├── app.py          Flask server
    ├── requirements.txt
    └── .env.example    OAuth config template
```
