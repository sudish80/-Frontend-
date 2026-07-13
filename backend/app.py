import sqlite3
import os
import json
from datetime import datetime, timedelta
from functools import wraps
from flask import Flask, request, jsonify, send_from_directory, redirect, url_for
from flask_cors import CORS
from werkzeug.security import generate_password_hash, check_password_hash
import jwt
from authlib.integrations.flask_client import OAuth
from authlib.integrations.flask_client import OAuthError

app = Flask(__name__, static_folder='..', static_url_path='')
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'your-secret-key-change-in-production')
app.config['JWT_EXPIRATION_HOURS'] = 24

CORS(app, supports_credentials=True)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')

# OAuth
oauth = OAuth(app)

oauth.register(
    name='google',
    client_id=os.environ.get('GOOGLE_CLIENT_ID', ''),
    client_secret=os.environ.get('GOOGLE_CLIENT_SECRET', ''),
    server_metadata_url='https://accounts.google.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

oauth.register(
    name='github',
    client_id=os.environ.get('GITHUB_CLIENT_ID', ''),
    client_secret=os.environ.get('GITHUB_CLIENT_SECRET', ''),
    access_token_url='https://github.com/login/oauth/access_token',
    authorize_url='https://github.com/login/oauth/authorize',
    client_kwargs={'scope': 'user:email'}
)

oauth.register(
    name='microsoft',
    client_id=os.environ.get('MICROSOFT_CLIENT_ID', ''),
    client_secret=os.environ.get('MICROSOFT_CLIENT_SECRET', ''),
    server_metadata_url='https://login.microsoftonline.com/common/v2.0/.well-known/openid-configuration',
    client_kwargs={'scope': 'openid email profile'}
)

oauth.register(
    name='twitter',
    client_id=os.environ.get('TWITTER_CLIENT_ID', ''),
    client_secret=os.environ.get('TWITTER_CLIENT_SECRET', ''),
    request_token_url='https://api.twitter.com/oauth/request_token',
    access_token_url='https://api.twitter.com/oauth/access_token',
    authorize_url='https://api.twitter.com/oauth/authenticate',
    client_kwargs={'scope': 'users.read tweet.read'}
)

oauth.register(
    name='apple',
    client_id=os.environ.get('APPLE_CLIENT_ID', ''),
    client_secret=os.environ.get('APPLE_CLIENT_SECRET', ''),
    server_metadata_url='https://appleid.apple.com/.well-known/openid-configuration',
    client_kwargs={'scope': 'name email'}
)

oauth.register(
    name='discord',
    client_id=os.environ.get('DISCORD_CLIENT_ID', ''),
    client_secret=os.environ.get('DISCORD_CLIENT_SECRET', ''),
    access_token_url='https://discord.com/api/oauth2/token',
    authorize_url='https://discord.com/api/oauth2/authorize',
    client_kwargs={'scope': 'identify email'}
)

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT,
            avatar TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        )
    ''')
    conn.execute('''
        CREATE TABLE IF NOT EXISTS oauth_accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            provider TEXT NOT NULL,
            provider_user_id TEXT NOT NULL,
            access_token TEXT,
            created_at TEXT DEFAULT (datetime('now')),
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            UNIQUE(provider, provider_user_id)
        )
    ''')
    conn.execute('''
        CREATE INDEX IF NOT EXISTS idx_oauth_provider
        ON oauth_accounts(provider, provider_user_id)
    ''')
    conn.commit()
    conn.close()

init_db()

def create_token_and_redirect(user):
    token = jwt.encode({
        'user_id': user['id'],
        'email': user['email'],
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }, app.config['SECRET_KEY'], algorithm='HS256')
    user_data = {'id': user['id'], 'name': user['name'], 'email': user['email']}
    redirect_url = f"/dashboard?token={token}&user={json.dumps(user_data)}"
    return redirect(redirect_url)

def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if not token:
            return jsonify({'error': 'Token is missing'}), 401
        try:
            data = jwt.decode(token, app.config['SECRET_KEY'], algorithms=['HS256'])
            conn = get_db()
            user = conn.execute('SELECT id, name, email, avatar, created_at FROM users WHERE id = ?', (data['user_id'],)).fetchone()
            conn.close()
            if not user:
                return jsonify({'error': 'User not found'}), 401
            kwargs['current_user'] = dict(user)
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        return f(*args, **kwargs)
    return decorated

def _get_oauth_user_info(provider, token_resp):
    client = oauth.create_client(provider)
    if provider == 'google':
        id_token = token_resp.get('id_token')
        userinfo = token_resp.get('userinfo')
        if userinfo:
            return userinfo
        resp = client.get('https://www.googleapis.com/oauth2/v3/userinfo')
        return resp.json()
    elif provider == 'github':
        headers = {'Authorization': f'Bearer {token_resp["access_token"]}'}
        resp = client.get('https://api.github.com/user', headers=headers)
        data = resp.json()
        email_resp = client.get('https://api.github.com/user/emails', headers=headers)
        emails = email_resp.json()
        primary = next((e for e in emails if e.get('primary')), emails[0] if emails else {})
        data['email'] = data.get('email') or primary.get('email', '')
        return data
    elif provider == 'microsoft':
        resp = client.get('https://graph.microsoft.com/v1.0/me')
        return resp.json()
    elif provider == 'twitter':
        resp = client.get('https://api.twitter.com/2/users/me', params={'user.fields': 'profile_image_url'})
        data = resp.json().get('data', {})
        return data
    elif provider == 'apple':
        id_token = token_resp.get('id_token')
        if id_token:
            from authlib.jose import jwt as ajwt
            claims = ajwt.decode(id_token, None)
            claims.validate()
            return claims
        return {}
    elif provider == 'discord':
        resp = client.get('https://discord.com/api/users/@me')
        return resp.json()
    return {}

def _find_or_create_oauth_user(provider, provider_user_id, name, email, avatar=''):
    conn = get_db()
    oauth_acc = conn.execute(
        'SELECT user_id FROM oauth_accounts WHERE provider = ? AND provider_user_id = ?',
        (provider, str(provider_user_id))
    ).fetchone()
    if oauth_acc:
        user = conn.execute('SELECT * FROM users WHERE id = ?', (oauth_acc['user_id'],)).fetchone()
        conn.close()
        return dict(user) if user else None
    if email:
        existing = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
        if existing:
            try:
                conn.execute('INSERT INTO oauth_accounts (user_id, provider, provider_user_id) VALUES (?, ?, ?)',
                            (existing['id'], provider, str(provider_user_id)))
                conn.commit()
            except sqlite3.IntegrityError:
                pass
            conn.close()
            return dict(existing)
    unique_email = email or f'{provider}_{provider_user_id}@oauth.local'
    display_name = name or f'{provider.title()} User'
    conn.execute('INSERT INTO users (name, email, avatar) VALUES (?, ?, ?)',
                (display_name, unique_email, avatar))
    conn.commit()
    user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    try:
        conn.execute('INSERT INTO oauth_accounts (user_id, provider, provider_user_id) VALUES (?, ?, ?)',
                    (user_id, provider, str(provider_user_id)))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return dict(user)

@app.route('/')
def serve_index():
    return send_from_directory(app.static_folder, 'index.html')

@app.route('/dashboard')
def serve_dashboard():
    return send_from_directory(app.static_folder, 'dashboard.html')

@app.route('/api/signup', methods=['POST'])
def signup():
    data = request.get_json()
    name = data.get('name', '').strip()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    if not name or not email or not password:
        return jsonify({'error': 'All fields are required'}), 400
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    conn = get_db()
    existing = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
    if existing:
        conn.close()
        return jsonify({'error': 'Email already registered'}), 409
    hashed_pw = generate_password_hash(password)
    conn.execute('INSERT INTO users (name, email, password) VALUES (?, ?, ?)', (name, email, hashed_pw))
    conn.commit()
    user_id = conn.execute('SELECT last_insert_rowid()').fetchone()[0]
    conn.close()
    token = jwt.encode({
        'user_id': user_id, 'email': email,
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }, app.config['SECRET_KEY'], algorithm='HS256')
    return jsonify({'token': token, 'user': {'id': user_id, 'name': name, 'email': email}}), 201

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    if not email or not password:
        return jsonify({'error': 'Email and password are required'}), 400
    conn = get_db()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()
    if not user or not user['password'] or not check_password_hash(user['password'], password):
        return jsonify({'error': 'Invalid email or password'}), 401
    token = jwt.encode({
        'user_id': user['id'], 'email': user['email'],
        'exp': datetime.utcnow() + timedelta(hours=app.config['JWT_EXPIRATION_HOURS'])
    }, app.config['SECRET_KEY'], algorithm='HS256')
    return jsonify({
        'token': token,
        'user': {'id': user['id'], 'name': user['name'], 'email': user['email']}
    })

@app.route('/api/me', methods=['GET'])
@token_required
def get_profile(current_user):
    return jsonify({'user': current_user})

@app.route('/api/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    conn = get_db()
    user = conn.execute('SELECT id FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()
    if not user:
        return jsonify({'error': 'Email not found'}), 404
    return jsonify({'message': 'Password reset link sent to your email (demo)'})

@app.route('/api/oauth/config', methods=['GET'])
def oauth_config():
    providers = ['google', 'github', 'microsoft', 'twitter', 'apple', 'discord']
    status = {}
    for p in providers:
        client = oauth.create_client(p)
        status[p] = bool(client.client_id and client.client_secret)
    return jsonify({'providers': status})

@app.route('/auth/<provider>/login')
def oauth_login(provider):
    providers = ['google', 'github', 'microsoft', 'twitter', 'apple', 'discord']
    if provider not in providers:
        return jsonify({'error': f'Unsupported provider: {provider}'}), 400
    try:
        client = oauth.create_client(provider)
        if not client.client_id:
            return jsonify({'error': f'{provider.title()} OAuth is not configured. Set {provider.upper()}_CLIENT_ID and {provider.upper()}_CLIENT_SECRET environment variables.'}), 400
        redirect_uri = url_for('oauth_callback', provider=provider, _external=True)
        return client.authorize_redirect(redirect_uri)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/auth/<provider>/callback')
def oauth_callback(provider):
    try:
        client = oauth.create_client(provider)
        token_resp = client.authorize_access_token()
        user_info = _get_oauth_user_info(provider, token_resp)
        name = user_info.get('name') or user_info.get('login') or user_info.get('given_name') or ''
        email = user_info.get('email') or ''
        avatar = user_info.get('picture') or user_info.get('avatar_url') or user_info.get('profile_image_url') or ''
        provider_user_id = str(user_info.get('sub') or user_info.get('id') or user_info.get('login') or '')
        if not provider_user_id:
            return jsonify({'error': 'Could not identify user from provider'}), 400
        user = _find_or_create_oauth_user(provider, provider_user_id, name, email, avatar)
        if not user:
            return jsonify({'error': 'Failed to create/find user'}), 500
        return create_token_and_redirect(user)
    except OAuthError as e:
        return jsonify({'error': f'OAuth error: {str(e)}'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
