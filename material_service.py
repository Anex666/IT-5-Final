"""
Material Service Module - CRUD operations for reviewer materials
Console-Based Reviewer System
"""

import sqlite3
from db_config import get_connection


# ============== Subject Management ==============

def create_subject(name: str) -> dict:
    """
    Create a new subject category.
    
    Args:
        name: Subject name (e.g., 'Mathematics', 'Science')
    
    Returns:
        dict with success status and message
    """
    if not name or not name.strip():
        return {"success": False, "message": "Subject name is required."}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('INSERT INTO subjects (name) VALUES (?)', (name.strip(),))
        conn.commit()
        return {"success": True, "message": f"Subject '{name}' created successfully.", "id": cursor.lastrowid}
    
    except sqlite3.IntegrityError:
        return {"success": False, "message": f"Subject '{name}' already exists."}
    
    finally:
        conn.close()


def get_all_subjects() -> list:
    """Get all subjects."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT id, name FROM subjects ORDER BY name')
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()


def get_subject_by_id(subject_id: int) -> dict:
    """Get a subject by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT id, name FROM subjects WHERE id = ?', (subject_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    finally:
        conn.close()


def delete_subject(subject_id: int) -> dict:
    """Delete a subject (will also delete related materials)."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('DELETE FROM subjects WHERE id = ?', (subject_id,))
        if cursor.rowcount > 0:
            conn.commit()
            return {"success": True, "message": "Subject deleted successfully."}
        return {"success": False, "message": "Subject not found."}
    
    finally:
        conn.close()


# ============== Material Management ==============

def create_material(title: str, original_text: str, source_type: str, subject_id: int, created_by: int) -> dict:
    """
    Create a new reviewer material.
    
    Args:
        title: Material title
        original_text: Full text content
        source_type: Type of source ('txt', 'pdf', 'docx', 'manual')
        subject_id: ID of the subject category
        created_by: ID of the admin user creating this
    
    Returns:
        dict with success status and message
    """
    if not title or not title.strip():
        return {"success": False, "message": "Title is required."}
    
    if not original_text or not original_text.strip():
        return {"success": False, "message": "Content is required."}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO materials (title, original_text, source_type, subject_id, created_by)
            VALUES (?, ?, ?, ?, ?)
        ''', (title.strip(), original_text, source_type, subject_id, created_by))
        
        conn.commit()
        return {"success": True, "message": f"Material '{title}' created successfully.", "id": cursor.lastrowid}
    
    except sqlite3.IntegrityError as e:
        return {"success": False, "message": f"Error creating material: {str(e)}"}
    
    finally:
        conn.close()


def get_all_materials() -> list:
    """Get all materials with their subject names."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT m.id, m.title, m.source_type, m.created_at,
                   s.name as subject_name, s.id as subject_id,
                   (SELECT COUNT(*) FROM summaries WHERE material_id = m.id) as has_summary
            FROM materials m
            JOIN subjects s ON m.subject_id = s.id
            ORDER BY m.created_at DESC
        ''')
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()


def get_materials_by_subject(subject_id: int) -> list:
    """Get all materials for a specific subject."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT m.id, m.title, m.source_type, m.created_at,
                   s.name as subject_name,
                   (SELECT COUNT(*) FROM summaries WHERE material_id = m.id) as has_summary
            FROM materials m
            JOIN subjects s ON m.subject_id = s.id
            WHERE m.subject_id = ?
            ORDER BY m.created_at DESC
        ''', (subject_id,))
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()


def get_material_by_id(material_id: int) -> dict:
    """Get a material by ID with full details."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT m.*, s.name as subject_name
            FROM materials m
            JOIN subjects s ON m.subject_id = s.id
            WHERE m.id = ?
        ''', (material_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    finally:
        conn.close()


def update_material(material_id: int, title: str = None, original_text: str = None, subject_id: int = None) -> dict:
    """Update an existing material."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Build dynamic update query
        updates = []
        params = []
        
        if title:
            updates.append("title = ?")
            params.append(title.strip())
        
        if original_text:
            updates.append("original_text = ?")
            params.append(original_text)
        
        if subject_id:
            updates.append("subject_id = ?")
            params.append(subject_id)
        
        if not updates:
            return {"success": False, "message": "No updates provided."}
        
        params.append(material_id)
        query = f"UPDATE materials SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, params)
        
        if cursor.rowcount > 0:
            conn.commit()
            return {"success": True, "message": "Material updated successfully."}
        return {"success": False, "message": "Material not found."}
    
    finally:
        conn.close()


def delete_material(material_id: int) -> dict:
    """Delete a material and its related data."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('DELETE FROM materials WHERE id = ?', (material_id,))
        if cursor.rowcount > 0:
            conn.commit()
            return {"success": True, "message": "Material deleted successfully."}
        return {"success": False, "message": "Material not found."}
    
    finally:
        conn.close()


# ============== Summary Management ==============

def save_summary(material_id: int, summary_text: str) -> dict:
    """
    Save or update a summary for a material.
    
    Args:
        material_id: ID of the material
        summary_text: Generated summary text
    
    Returns:
        dict with success status and message
    """
    if not summary_text or not summary_text.strip():
        return {"success": False, "message": "Summary text is required."}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Use INSERT OR REPLACE to update if exists
        cursor.execute('''
            INSERT OR REPLACE INTO summaries (material_id, summary_text)
            VALUES (?, ?)
        ''', (material_id, summary_text.strip()))
        
        conn.commit()
        return {"success": True, "message": "Summary saved successfully."}
    
    except Exception as e:
        return {"success": False, "message": f"Error saving summary: {str(e)}"}
    
    finally:
        conn.close()


def get_summary(material_id: int) -> dict:
    """Get the summary for a material."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, summary_text, created_at
            FROM summaries WHERE material_id = ?
        ''', (material_id,))
        row = cursor.fetchone()
        return dict(row) if row else None
    
    finally:
        conn.close()
