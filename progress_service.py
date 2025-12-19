"""
Progress Service Module - Track and display student progress
Console-Based Reviewer System
"""

from db_config import get_connection
from datetime import datetime


def record_quiz_attempt(user_id: int, material_id: int, score: int, total_questions: int) -> dict:
    """
    Record a quiz attempt.
    
    Args:
        user_id: ID of the student
        material_id: ID of the material/quiz
        score: Number of correct answers
        total_questions: Total number of questions
    
    Returns:
        dict with success status and message
    """
    if score < 0 or total_questions <= 0:
        return {"success": False, "message": "Invalid score or total questions."}
    
    if score > total_questions:
        return {"success": False, "message": "Score cannot exceed total questions."}
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            INSERT INTO quiz_attempts (user_id, material_id, score, total_questions)
            VALUES (?, ?, ?, ?)
        ''', (user_id, material_id, score, total_questions))
        
        conn.commit()
        
        percentage = round((score / total_questions) * 100, 1)
        return {
            "success": True, 
            "message": f"Quiz attempt recorded. Score: {score}/{total_questions} ({percentage}%)",
            "id": cursor.lastrowid
        }
    
    except Exception as e:
        return {"success": False, "message": f"Error recording attempt: {str(e)}"}
    
    finally:
        conn.close()


def get_user_attempts(user_id: int, limit: int = 20) -> list:
    """
    Get quiz attempts for a specific user.
    
    Args:
        user_id: ID of the student
        limit: Maximum number of records to return
    
    Returns:
        List of attempt records with material info
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT qa.id, qa.score, qa.total_questions, qa.taken_at,
                   m.title as material_title,
                   s.name as subject_name,
                   ROUND((qa.score * 100.0 / qa.total_questions), 1) as percentage
            FROM quiz_attempts qa
            JOIN materials m ON qa.material_id = m.id
            JOIN subjects s ON m.subject_id = s.id
            WHERE qa.user_id = ?
            ORDER BY qa.taken_at DESC
            LIMIT ?
        ''', (user_id, limit))
        
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()


def get_user_stats(user_id: int) -> dict:
    """
    Get overall statistics for a user.
    
    Args:
        user_id: ID of the student
    
    Returns:
        dict with overall stats
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Get overall stats
        cursor.execute('''
            SELECT 
                COUNT(*) as total_attempts,
                SUM(score) as total_correct,
                SUM(total_questions) as total_questions,
                AVG(score * 100.0 / total_questions) as avg_percentage,
                MAX(score * 100.0 / total_questions) as best_percentage
            FROM quiz_attempts
            WHERE user_id = ?
        ''', (user_id,))
        
        row = cursor.fetchone()
        
        if not row or row['total_attempts'] == 0:
            return {
                "total_attempts": 0,
                "total_correct": 0,
                "total_questions": 0,
                "avg_percentage": 0.0,
                "best_percentage": 0.0,
                "subjects_studied": 0
            }
        
        # Get unique subjects studied
        cursor.execute('''
            SELECT COUNT(DISTINCT m.subject_id)
            FROM quiz_attempts qa
            JOIN materials m ON qa.material_id = m.id
            WHERE qa.user_id = ?
        ''', (user_id,))
        
        subjects_count = cursor.fetchone()[0]
        
        return {
            "total_attempts": row['total_attempts'],
            "total_correct": row['total_correct'] or 0,
            "total_questions": row['total_questions'] or 0,
            "avg_percentage": round(row['avg_percentage'] or 0, 1),
            "best_percentage": round(row['best_percentage'] or 0, 1),
            "subjects_studied": subjects_count
        }
    
    finally:
        conn.close()


def get_subject_progress(user_id: int) -> list:
    """
    Get progress breakdown by subject.
    
    Args:
        user_id: ID of the student
    
    Returns:
        List of subject progress records
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT 
                s.name as subject_name,
                COUNT(qa.id) as attempts,
                AVG(qa.score * 100.0 / qa.total_questions) as avg_percentage,
                MAX(qa.score * 100.0 / qa.total_questions) as best_percentage
            FROM quiz_attempts qa
            JOIN materials m ON qa.material_id = m.id
            JOIN subjects s ON m.subject_id = s.id
            WHERE qa.user_id = ?
            GROUP BY s.id
            ORDER BY avg_percentage DESC
        ''', (user_id,))
        
        return [
            {
                "subject": row['subject_name'],
                "attempts": row['attempts'],
                "avg_percentage": round(row['avg_percentage'], 1),
                "best_percentage": round(row['best_percentage'], 1)
            }
            for row in cursor.fetchall()
        ]
    
    finally:
        conn.close()


def get_material_attempts(material_id: int, user_id: int) -> list:
    """
    Get all attempts for a specific material by a user.
    
    Args:
        material_id: ID of the material
        user_id: ID of the student
    
    Returns:
        List of attempt records
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, score, total_questions, taken_at,
                   ROUND((score * 100.0 / total_questions), 1) as percentage
            FROM quiz_attempts
            WHERE material_id = ? AND user_id = ?
            ORDER BY taken_at DESC
        ''', (material_id, user_id))
        
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()


def get_recent_activity(user_id: int, days: int = 7) -> list:
    """
    Get recent quiz activity for a user.
    
    Args:
        user_id: ID of the student
        days: Number of days to look back
    
    Returns:
        List of recent activities
    """
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT qa.taken_at, m.title as material_title, 
                   qa.score, qa.total_questions,
                   ROUND((qa.score * 100.0 / qa.total_questions), 1) as percentage
            FROM quiz_attempts qa
            JOIN materials m ON qa.material_id = m.id
            WHERE qa.user_id = ?
            AND qa.taken_at >= datetime('now', ? || ' days')
            ORDER BY qa.taken_at DESC
        ''', (user_id, -days))
        
        return [dict(row) for row in cursor.fetchall()]
    
    finally:
        conn.close()
