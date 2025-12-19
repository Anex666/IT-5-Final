"""
User Service Module - Registration, login, and role management
Console-Based Reviewer System
"""

import sqlite3
import hashlib
import secrets
from db_config import get_connection


def hash_password(password: str, salt: str = None) -> tuple:
    """
    Hash a password with SHA-256 and a random salt.
    Returns (password_hash, salt) tuple.
    """
    if salt is None:
        salt = secrets.token_hex(16)
    password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
    return password_hash, salt


def register_user(username: str, password: str, role: str = 'student') -> dict:
    """
    Register a new user in the system.
    First user registered becomes admin automatically.
    
    Args:
        username: Unique username
        password: Plain text password (will be hashed)
        role: 'student' or 'admin' (default: student)
    
    Returns:
        dict with success status and message
    """
    if not username or not password:
        return {"success": False, "message": "Username and password are required."}
    
    if len(password) < 4:
        return {"success": False, "message": "Password must be at least 4 characters."}
    
    if role not in ('student', 'admin'):
        return {"success": False, "message": "Invalid role. Must be 'student' or 'admin'."}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Check if this is the first user (make them admin)
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        
        if user_count == 0:
            role = 'admin'
            print("First user registered as admin.")
        
        # Hash the password
        password_hash, salt = hash_password(password)
        
        # Insert user
        cursor.execute('''
            INSERT INTO users (username, password_hash, salt, role)
            VALUES (?, ?, ?, ?)
        ''', (username, password_hash, salt, role))
        
        conn.commit()
        return {"success": True, "message": f"User '{username}' registered successfully as {role}."}
    
    except sqlite3.IntegrityError:
        return {"success": False, "message": f"Username '{username}' already exists."}
    
    finally:
        conn.close()


def login_user(username: str, password: str) -> dict:
    """
    Authenticate a user and return their info.
    
    Args:
        username: Username to authenticate
        password: Plain text password
    
    Returns:
        dict with success status, message, and user data if successful
    """
    if not username or not password:
        return {"success": False, "message": "Username and password are required.", "user": None}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, username, password_hash, salt, role
            FROM users WHERE username = ?
        ''', (username,))
        
        user = cursor.fetchone()
        
        if not user:
            return {"success": False, "message": "Invalid username or password.", "user": None}
        
        # Verify password
        password_hash, _ = hash_password(password, user['salt'])
        
        if password_hash != user['password_hash']:
            return {"success": False, "message": "Invalid username or password.", "user": None}
        
        # Return user data (without password info)
        return {
            "success": True,
            "message": f"Welcome, {user['username']}!",
            "user": {
                "id": user['id'],
                "username": user['username'],
                "role": user['role']
            }
        }
    
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> dict:
    """Get user information by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, username, role, created_at
            FROM users WHERE id = ?
        ''', (user_id,))
        
        user = cursor.fetchone()
        
        if user:
            return {
                "id": user['id'],
                "username": user['username'],
                "role": user['role'],
                "created_at": user['created_at']
            }
        return None
    
    finally:
        conn.close()


def is_admin(user: dict) -> bool:
    """Check if the given user has admin role."""
    return user and user.get('role') == 'admin'


def get_all_users() -> list:
    """Get all users (admin only function)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, username, role, created_at
            FROM users ORDER BY created_at DESC
        ''')
        
        users = cursor.fetchall()
        return [dict(user) for user in users]
    
    finally:
        conn.close()
