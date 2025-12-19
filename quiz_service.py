"""
Quiz Service Module - Quiz question management and quiz taking
Console-Based Reviewer System
"""

import json
import random
from db_config import get_connection


# ============== Quiz Question Management (Admin) ==============

def create_question(material_id: int, question_type: str, question_text: str, 
                    correct_answer: str, choices: list = None) -> dict:
    """
    Create a new quiz question.
    
    Args:
        material_id: ID of the related material
        question_type: 'mcq', 'tf', or 'identification'
        question_text: The question text
        correct_answer: The correct answer
        choices: List of choices (required for MCQ)
    
    Returns:
        dict with success status and message
    """
    # Validate inputs
    if question_type not in ('mcq', 'tf', 'identification'):
        return {"success": False, "message": "Invalid question type. Use 'mcq', 'tf', or 'identification'."}
    
    if not question_text or not question_text.strip():
        return {"success": False, "message": "Question text is required."}
    
    if not correct_answer or not correct_answer.strip():
        return {"success": False, "message": "Correct answer is required."}
    
    # Validate MCQ choices
    if question_type == 'mcq':
        if not choices or len(choices) < 2:
            return {"success": False, "message": "MCQ requires at least 2 choices."}
        if correct_answer not in choices:
            return {"success": False, "message": "Correct answer must be one of the choices."}
    
    # Validate TF answer
    if question_type == 'tf':
        if correct_answer.lower() not in ('true', 'false'):
            return {"success": False, "message": "True/False answer must be 'true' or 'false'."}
        correct_answer = correct_answer.lower()
    
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        # Store choices as JSON string
        choices_json = json.dumps(choices) if choices else None
        
        cursor.execute('''
            INSERT INTO quiz_questions (material_id, question_type, question_text, correct_answer, choices)
            VALUES (?, ?, ?, ?, ?)
        ''', (material_id, question_type, question_text.strip(), correct_answer.strip(), choices_json))
        
        conn.commit()
        return {"success": True, "message": "Question created successfully.", "id": cursor.lastrowid}
    
    except Exception as e:
        return {"success": False, "message": f"Error creating question: {str(e)}"}
    
    finally:
        conn.close()


def get_questions_for_material(material_id: int) -> list:
    """Get all questions for a specific material."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, question_type, question_text, correct_answer, choices, created_at
            FROM quiz_questions
            WHERE material_id = ?
            ORDER BY created_at
        ''', (material_id,))
        
        questions = []
        for row in cursor.fetchall():
            q = dict(row)
            # Parse choices JSON
            if q['choices']:
                q['choices'] = json.loads(q['choices'])
            questions.append(q)
        
        return questions
    
    finally:
        conn.close()


def get_question_by_id(question_id: int) -> dict:
    """Get a question by ID."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('''
            SELECT id, material_id, question_type, question_text, correct_answer, choices
            FROM quiz_questions WHERE id = ?
        ''', (question_id,))
        
        row = cursor.fetchone()
        if row:
            q = dict(row)
            if q['choices']:
                q['choices'] = json.loads(q['choices'])
            return q
        return None
    
    finally:
        conn.close()


def update_question(question_id: int, question_text: str = None, correct_answer: str = None, 
                    choices: list = None) -> dict:
    """Update an existing question."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        updates = []
        params = []
        
        if question_text:
            updates.append("question_text = ?")
            params.append(question_text.strip())
        
        if correct_answer:
            updates.append("correct_answer = ?")
            params.append(correct_answer.strip())
        
        if choices is not None:
            updates.append("choices = ?")
            params.append(json.dumps(choices))
        
        if not updates:
            return {"success": False, "message": "No updates provided."}
        
        params.append(question_id)
        query = f"UPDATE quiz_questions SET {', '.join(updates)} WHERE id = ?"
        
        cursor.execute(query, params)
        
        if cursor.rowcount > 0:
            conn.commit()
            return {"success": True, "message": "Question updated successfully."}
        return {"success": False, "message": "Question not found."}
    
    finally:
        conn.close()


def delete_question(question_id: int) -> dict:
    """Delete a question."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('DELETE FROM quiz_questions WHERE id = ?', (question_id,))
        if cursor.rowcount > 0:
            conn.commit()
            return {"success": True, "message": "Question deleted successfully."}
        return {"success": False, "message": "Question not found."}
    
    finally:
        conn.close()


def get_question_count(material_id: int) -> int:
    """Get the number of questions for a material."""
    conn = get_connection()
    cursor = conn.cursor()
    
    try:
        cursor.execute('SELECT COUNT(*) FROM quiz_questions WHERE material_id = ?', (material_id,))
        return cursor.fetchone()[0]
    
    finally:
        conn.close()


# ============== Quiz Taking (Student) ==============

def get_quiz(material_id: int, shuffle: bool = True) -> list:
    """
    Get questions for taking a quiz.
    Returns questions without showing correct answers.
    
    Args:
        material_id: ID of the material
        shuffle: Whether to shuffle question order
    
    Returns:
        List of question dicts (without correct answers)
    """
    questions = get_questions_for_material(material_id)
    
    if shuffle:
        random.shuffle(questions)
    
    # Remove correct answers from response
    quiz_questions = []
    for q in questions:
        quiz_q = {
            'id': q['id'],
            'question_type': q['question_type'],
            'question_text': q['question_text'],
            'choices': q.get('choices')
        }
        
        # Shuffle MCQ choices too
        if quiz_q['choices'] and shuffle:
            random.shuffle(quiz_q['choices'])
        
        quiz_questions.append(quiz_q)
    
    return quiz_questions


def check_answer(question_id: int, user_answer: str) -> dict:
    """
    Check if a user's answer is correct.
    
    Args:
        question_id: ID of the question
        user_answer: User's answer
    
    Returns:
        dict with is_correct status and correct_answer
    """
    question = get_question_by_id(question_id)
    
    if not question:
        return {"is_correct": False, "message": "Question not found."}
    
    correct = question['correct_answer'].strip().lower()
    user = user_answer.strip().lower()
    
    is_correct = correct == user
    
    return {
        "is_correct": is_correct,
        "correct_answer": question['correct_answer'],
        "message": "Correct!" if is_correct else "Incorrect."
    }


def take_quiz(material_id: int, user_answers: dict) -> dict:
    """
    Grade a complete quiz.
    
    Args:
        material_id: ID of the material
        user_answers: Dict of {question_id: user_answer}
    
    Returns:
        dict with score, total, percentage, and results per question
    """
    questions = get_questions_for_material(material_id)
    
    if not questions:
        return {"success": False, "message": "No questions found for this material."}
    
    results = []
    correct_count = 0
    
    for q in questions:
        q_id = q['id']
        user_answer = user_answers.get(q_id, "")
        
        result = check_answer(q_id, user_answer)
        
        if result['is_correct']:
            correct_count += 1
        
        results.append({
            'question_id': q_id,
            'question': q['question_text'],
            'your_answer': user_answer,
            'correct_answer': result['correct_answer'],
            'is_correct': result['is_correct']
        })
    
    total = len(questions)
    percentage = round((correct_count / total) * 100, 1) if total > 0 else 0
    
    return {
        "success": True,
        "score": correct_count,
        "total": total,
        "percentage": percentage,
        "results": results
    }
