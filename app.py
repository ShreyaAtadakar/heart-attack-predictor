from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import sqlite3
import hashlib
import os
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this to a random secret key

# Initialize database
def init_db():
    conn = sqlite3.connect('heart_health.db')
    c = conn.cursor()
    
    # Create users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            phone TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create predictions table
    c.execute('''
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            image_name TEXT,
            prediction_result TEXT,
            risk_score REAL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Hash password
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

# Routes
@app.route('/')
def home():
    return redirect('/login')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'GET':
        return render_template('register.html')
    
    # Handle POST request
    data = request.get_json()
    
    fullname = data.get('fullname')
    email = data.get('email')
    phone = data.get('phone')
    username = data.get('username')
    password = data.get('password')
    
    # Basic validation
    if not all([fullname, email, phone, username, password]):
        return jsonify({'success': False, 'message': 'All fields are required!'})
    
    # Check password length
    if len(password) < 6:
        return jsonify({'success': False, 'message': 'Password must be at least 6 characters!'})
    
    # Check if username or email already exists
    conn = sqlite3.connect('heart_health.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM users WHERE username = ? OR email = ?', (username, email))
    if c.fetchone():
        conn.close()
        return jsonify({'success': False, 'message': 'Username or email already exists!'})
    
    # Insert new user
    hashed_password = hash_password(password)
    c.execute('''
        INSERT INTO users (fullname, email, phone, username, password)
        VALUES (?, ?, ?, ?, ?)
    ''', (fullname, email, phone, username, hashed_password))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'message': 'Registration successful! Redirecting to login...'
    })

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'GET':
        return render_template('login.html')
    
    # Handle POST request
    data = request.get_json()
    
    username = data.get('username')
    password = data.get('password')
    
    if not username or not password:
        return jsonify({'success': False, 'message': 'Username and password are required!'})
    
    # Check credentials
    conn = sqlite3.connect('heart_health.db')
    c = conn.cursor()
    
    hashed_password = hash_password(password)
    c.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, hashed_password))
    user = c.fetchone()
    
    if user:
        # Set session
        session['user_id'] = user[0]
        session['username'] = user[4]
        session['fullname'] = user[1]
        
        conn.close()
        return jsonify({
            'success': True,
            'message': 'Login successful! Redirecting to dashboard...'
        })
    else:
        conn.close()
        return jsonify({'success': False, 'message': 'Invalid username or password!'})

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect('/login')
    
    # Get user info
    conn = sqlite3.connect('heart_health.db')
    c = conn.cursor()
    
    c.execute('SELECT * FROM users WHERE id = ?', (session['user_id'],))
    user = c.fetchone()
    
    # Get user's prediction history
    c.execute('''
        SELECT * FROM predictions 
        WHERE user_id = ? 
        ORDER BY created_at DESC 
        LIMIT 5
    ''', (session['user_id'],))
    predictions = c.fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         user=user, 
                         predictions=predictions,
                         username=session['username'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/api/predict', methods=['POST'])
def predict():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Please login first!'})
    
    # In a real application, you would:
    # 1. Receive and save the uploaded image
    # 2. Preprocess the image
    # 3. Run it through your ML model
    # 4. Return the prediction
    
    # For now, we'll simulate a prediction
    import random
    
    # Simulate ML model prediction
    risk_score = random.uniform(10, 90)  # Random score between 10% and 90%
    
    if risk_score < 30:
        result = "Low Risk"
        color = "green"
    elif risk_score < 60:
        result = "Moderate Risk"
        color = "orange"
    else:
        result = "High Risk"
        color = "red"
    
    # Save prediction to database
    conn = sqlite3.connect('heart_health.db')
    c = conn.cursor()
    
    c.execute('''
        INSERT INTO predictions (user_id, image_name, prediction_result, risk_score)
        VALUES (?, ?, ?, ?)
    ''', (session['user_id'], 'test_image.jpg', result, risk_score))
    
    conn.commit()
    conn.close()
    
    return jsonify({
        'success': True,
        'prediction': {
            'result': result,
            'score': round(risk_score, 2),
            'color': color,
            'recommendation': get_recommendation(risk_score)
        }
    })

def get_recommendation(score):
    if score < 30:
        return "Continue with your healthy lifestyle. Regular checkups are still recommended."
    elif score < 60:
        return "Consider lifestyle changes: regular exercise, healthy diet, and stress management."
    else:
        return "Consult a cardiologist. Consider advanced screening and immediate lifestyle changes."

if __name__ == '__main__':
    init_db()  # Initialize database
    app.run(debug=True, port=5000)