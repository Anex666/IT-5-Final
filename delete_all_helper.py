"""
Delete All Questions Helper - Bulk delete quiz questions
"""

from material_service import get_material_by_id
from quiz_service import get_question_count
from cli_utils import get_input, print_error, print_info, print_success, pause, get_confirmation
from db_config import get_connection


def delete_all_questions_menu():
    """Delete all quiz questions for a material."""
    try:
        material_id = int(get_input("\nMaterial ID: ") or 0)
    except ValueError:
        print_error("Invalid input. Please enter a valid material ID number.")
        pause()
        return
    
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    question_count = get_question_count(material_id)
    
    if question_count == 0:
        print_info(f"No questions found for '{material['title']}'.")
        pause()
        return
    
    print_info(f"Material: {material['title']}")
    print_info(f"Total questions: {question_count}")
    
    if get_confirmation(f"\nDelete ALL {question_count} questions for this material? THIS CANNOT BE UNDONE! "):
        from db_config import get_connection
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM quiz_questions WHERE material_id = ?", (material_id,))
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        
        print_success(f"Deleted {deleted} questions successfully!")
    else:
        print_info("Deletion cancelled.")
    
    pause()
