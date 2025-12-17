from flask import Flask, render_template, request, redirect, url_for, jsonify, session, flash
import sqlite3
import os
from datetime import datetime
from functools import wraps
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = 'your-secret-key-change-in-production'

DATABASE = 'polling.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def admin_required(view_func):
    """Decorator to restrict routes to logged-in admin users only."""

    @wraps(view_func)
    def wrapped_view(*args, **kwargs):
        user_id = session.get("user_id")

        if not user_id:
            flash("Please log in as admin to access that page.", "error")
            return redirect(url_for("login"))

        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT is_admin FROM users WHERE id = ?", (user_id,))
        user = cursor.fetchone()
        conn.close()

        if not user or not user["is_admin"]:
            flash("You are not authorized to access the admin panel.", "error")
            return redirect(url_for("index"))

        return view_func(*args, **kwargs)

    return wrapped_view

def migrate_db():
    """Migrate existing database to keep schema up to date."""
    conn = get_db()
    cursor = conn.cursor()

    try:
        # --- votes.user_id column (for linking votes to users) ---
        cursor.execute("PRAGMA table_info(votes)")
        vote_columns = [column[1] for column in cursor.fetchall()]

        if "user_id" not in vote_columns:
            cursor.execute("ALTER TABLE votes ADD COLUMN user_id INTEGER")
            conn.commit()
            print("Database migrated: Added user_id column to votes table")

        # --- users.is_admin column (for admin flag) ---
        cursor.execute("PRAGMA table_info(users)")
        user_columns = [column[1] for column in cursor.fetchall()]

        if "is_admin" not in user_columns:
            cursor.execute(
                "ALTER TABLE users ADD COLUMN is_admin INTEGER DEFAULT 0"
            )
            conn.commit()
            print("Database migrated: Added is_admin column to users table")

    except Exception as e:
        print(f"Migration check: {e}")
    finally:
        conn.close()

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Create users table
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    
    # Create polls table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS polls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create options table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS options (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_text TEXT NOT NULL,
            FOREIGN KEY (poll_id) REFERENCES polls (id) ON DELETE CASCADE
        )
    ''')
    
    # Create votes table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            poll_id INTEGER NOT NULL,
            option_id INTEGER NOT NULL,
            user_id INTEGER,
            user_ip TEXT,
            voted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (poll_id) REFERENCES polls (id) ON DELETE CASCADE,
            FOREIGN KEY (option_id) REFERENCES options (id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
        )
    ''')
    
    conn.commit()
    conn.close()

    # Run migrations to align existing DBs with latest schema
    migrate_db()

    # Ensure a default admin user exists
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM users WHERE username = ?", ("admin",))
    admin_user = cursor.fetchone()

    if not admin_user:
        default_admin_password = "admin123"
        password_hash = generate_password_hash(default_admin_password)
        cursor.execute(
            "INSERT INTO users (username, email, password_hash, is_admin) "
            "VALUES (?, ?, ?, ?)",
            ("admin", "admin@example.com", password_hash, 1),
        )
        conn.commit()
        print("Created default admin user: username='admin', password='admin123'")

    conn.close()

@app.route('/')
def index():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM polls ORDER BY created_at DESC')
    polls = cursor.fetchall()
    conn.close()
    user_logged_in = 'user_id' in session
    username = session.get('username', None)
    return render_template('index.html', polls=polls, user_logged_in=user_logged_in, username=username)

@app.route('/admin')
@admin_required
def admin():
    conn = get_db()
    cursor = conn.cursor()
    
    # Get all polls with vote statistics
    cursor.execute('SELECT * FROM polls ORDER BY created_at DESC')
    polls = cursor.fetchall()
    
    # Get vote statistics for each poll
    polls_with_stats = []
    for poll in polls:
        poll_id = poll['id']
        
        # Get total votes for this poll
        cursor.execute('SELECT COUNT(*) as total FROM votes WHERE poll_id = ?', (poll_id,))
        total_votes = cursor.fetchone()['total']
        
        # Get votes per option
        cursor.execute('''
            SELECT o.id, o.option_text, COUNT(v.id) as vote_count
            FROM options o
            LEFT JOIN votes v ON o.id = v.option_id
            WHERE o.poll_id = ?
            GROUP BY o.id, o.option_text
            ORDER BY vote_count DESC
        ''', (poll_id,))
        option_stats = cursor.fetchall()
        
        polls_with_stats.append({
            'poll': poll,
            'total_votes': total_votes,
            'options': option_stats
        })
    
    conn.close()
    return render_template('admin.html', polls_with_stats=polls_with_stats)

@app.route('/create_poll', methods=['POST'])
@admin_required
def create_poll():
    question = request.form.get('question')
    options = request.form.getlist('options')
    
    if not question or not options:
        return redirect(url_for('admin'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Insert poll
    cursor.execute('INSERT INTO polls (question) VALUES (?)', (question,))
    poll_id = cursor.lastrowid
    
    # Insert options
    for option_text in options:
        if option_text.strip():
            cursor.execute('INSERT INTO options (poll_id, option_text) VALUES (?, ?)', 
                         (poll_id, option_text.strip()))
    
    conn.commit()
    conn.close()
    
    return redirect(url_for('admin'))

@app.route('/poll/<int:poll_id>')
def view_poll(poll_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # Get poll
    cursor.execute('SELECT * FROM polls WHERE id = ?', (poll_id,))
    poll = cursor.fetchone()
    
    if not poll:
        return redirect(url_for('index'))
    
    # Get options
    cursor.execute('SELECT * FROM options WHERE poll_id = ?', (poll_id,))
    options = cursor.fetchall()
    
    # Check if user already voted
    has_voted = False
    user_id = session.get('user_id')
    user_ip = request.remote_addr
    
    if user_id:
        # Check by user_id if logged in
        cursor.execute('SELECT * FROM votes WHERE poll_id = ? AND user_id = ?', 
                      (poll_id, user_id))
        has_voted = cursor.fetchone() is not None
    else:
        # Check by IP if not logged in
        cursor.execute('SELECT * FROM votes WHERE poll_id = ? AND user_ip = ? AND user_id IS NULL', 
                      (poll_id, user_ip))
        has_voted = cursor.fetchone() is not None
    
    conn.close()
    
    user_logged_in = 'user_id' in session
    return render_template('poll.html', poll=poll, options=options, has_voted=has_voted, user_logged_in=user_logged_in)

@app.route('/vote', methods=['POST'])
def vote():
    poll_id = request.form.get('poll_id')
    option_id = request.form.get('option_id')
    user_id = session.get('user_id')
    user_ip = request.remote_addr
    
    if not poll_id or not option_id:
        return redirect(url_for('index'))
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Check if user already voted
    if user_id:
        cursor.execute('SELECT * FROM votes WHERE poll_id = ? AND user_id = ?', 
                      (poll_id, user_id))
    else:
        cursor.execute('SELECT * FROM votes WHERE poll_id = ? AND user_ip = ? AND user_id IS NULL', 
                      (poll_id, user_ip))
    
    if cursor.fetchone():
        conn.close()
        return jsonify({'success': False, 'message': 'You have already voted on this poll!'})
    
    # Insert vote
    if user_id:
        cursor.execute('INSERT INTO votes (poll_id, option_id, user_id, user_ip) VALUES (?, ?, ?, ?)', 
                      (poll_id, option_id, user_id, user_ip))
    else:
        cursor.execute('INSERT INTO votes (poll_id, option_id, user_ip) VALUES (?, ?, ?)', 
                      (poll_id, option_id, user_ip))
    
    conn.commit()
    conn.close()
    
    return jsonify({'success': True, 'message': 'Vote recorded successfully!'})

@app.route('/results/<int:poll_id>')
def results(poll_id):
    conn = get_db()
    cursor = conn.cursor()
    
    # Get poll
    cursor.execute('SELECT * FROM polls WHERE id = ?', (poll_id,))
    poll = cursor.fetchone()
    
    if not poll:
        return redirect(url_for('index'))
    
    # Get options with vote counts
    cursor.execute('''
        SELECT o.id, o.option_text, COUNT(v.id) as vote_count
        FROM options o
        LEFT JOIN votes v ON o.id = v.option_id
        WHERE o.poll_id = ?
        GROUP BY o.id, o.option_text
        ORDER BY vote_count DESC
    ''', (poll_id,))
    results = cursor.fetchall()
    
    # Get total votes
    cursor.execute('SELECT COUNT(*) as total FROM votes WHERE poll_id = ?', (poll_id,))
    total_votes = cursor.fetchone()['total']
    
    conn.close()
    
    return render_template('results.html', poll=poll, results=results, total_votes=total_votes)

@app.route('/delete_poll/<int:poll_id>', methods=['POST'])
@admin_required
def delete_poll(poll_id):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute('DELETE FROM polls WHERE id = ?', (poll_id,))
    conn.commit()
    conn.close()
    return redirect(url_for('admin'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        
        if not username or not email or not password:
            flash('All fields are required!', 'error')
            return redirect(url_for('register'))
        
        if password != confirm_password:
            flash('Passwords do not match!', 'error')
            return redirect(url_for('register'))
        
        if len(password) < 6:
            flash('Password must be at least 6 characters long!', 'error')
            return redirect(url_for('register'))
        
        conn = get_db()
        cursor = conn.cursor()
        
        # Check if username exists
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        if cursor.fetchone():
            conn.close()
            flash('Username already exists!', 'error')
            return redirect(url_for('register'))
        
        # Check if email exists
        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        if cursor.fetchone():
            conn.close()
            flash('Email already registered!', 'error')
            return redirect(url_for('register'))
        
        # Create user
        password_hash = generate_password_hash(password)
        cursor.execute('INSERT INTO users (username, email, password_hash) VALUES (?, ?, ?)', 
                      (username, email, password_hash))
        
        conn.commit()
        conn.close()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        if not username or not password:
            flash('Please enter both username and password!', 'error')
            return redirect(url_for('login'))
        
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        user = cursor.fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash(f'Welcome back, {username}!', 'success')
            return redirect(url_for('index'))
        else:
            flash('Invalid username or password!', 'error')
            return redirect(url_for('login'))
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('index'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5000)

