<p align="center">
  <img src="ui-preview.svg" alt="3D Login UI Preview" width="100%"/>
</p>

# 3D Login App

A futuristic 3D authentication page built with Three.js and a Flask backend.

<p align="center">
  <img src="https://img.shields.io/badge/Three.js-000000?style=for-the-badge&logo=three.js&logoColor=white" alt="Three.js"/>
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white" alt="Flask"/>
  <img src="https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" alt="SQLite"/>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
</p>

---

## Architecture

<p align="center">
  <img src="architecture.svg" alt="System Architecture" width="100%"/>
</p>

---

## Features

| Feature | Description |
|---------|-------------|
| **3D Scene** | Interactive torus knot, floating orbs, particles, and rings |
| **Email/Password Auth** | Sign up, sign in, forgot password |
| **Social Login** | Google, GitHub, Microsoft (Azure), Twitter/X, Discord, Apple |
| **Glassmorphism UI** | Blurred card overlay with gradient accents |
| **SQLite Database** | User and OAuth account storage |
| **JWT Tokens** | Secure session management |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Three.js, HTML/CSS/JS (vanilla) |
| Backend | Flask, SQLite, Authlib |
| Auth | JWT, bcrypt, OAuth 2.0 / OpenID Connect |

---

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

---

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

---

## OAuth Providers

| Provider | Callback URL |
|----------|-------------|
| Google | `/auth/google/callback` |
| GitHub | `/auth/github/callback` |
| Microsoft | `/auth/microsoft/callback` |
| Twitter/X | `/auth/twitter/callback` |
| Discord | `/auth/discord/callback` |
| Apple | `/auth/apple/callback` |
