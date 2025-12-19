"""
Auto-Generate Quiz Helper - LLM-based quiz question generation
"""

from material_service import get_material_by_id, get_summary
from quiz_service import create_question
from summarizer import generate_quiz_questions
from cli_utils import (
    clear_screen, print_header, print_subheader,
    get_input, print_error, print_info, print_success, pause
)


def auto_generate_questions_menu():
    """Auto-generate quiz questions using LLM based on material content."""
    clear_screen()
    print_header("AUTO-GENERATE QUIZ QUESTIONS")
    
    material_id = int(get_input("Material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    print_info(f"Generating questions for: {material['title']}")
    
    # Check if summary exists, prefer summary over original for question generation
    summary = get_summary(material_id)
    if summary:
        print_info("Using summary for question generation...")
        source_text = summary['summary_text']
    else:
        print_info("No summary found. Using original text...")
        source_text = material['original_text']
    
    # Ask how many questions to generate
    num_questions_str = get_input("\nHow many questions to generate? (default: 5): ", required=False)
    num_questions = int(num_questions_str) if num_questions_str and num_questions_str.isdigit() else 5
    
    print_info(f"Generating {num_questions} questions using Ollama... This may take a moment.")
    print()
    
    # Generate questions using LLM
    result = generate_quiz_questions(source_text, num_questions)
    
    if not result["success"]:
        print_error(result["message"])
        pause()
        return
    
    # Parse and collect questions (don't add yet)
    questions_text = result["questions"]
    parsed_questions = []
    
    print_info("Parsing generated questions...")
    print()
    
    # Try to parse the LLM output - it's less structured, so we'll be lenient
    lines = questions_text.split('\n')
    current_question = {}
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # Try to extract question details
        if line.upper().startswith('TYPE:') or line.upper().startswith('Q:') or line.upper().startswith('A:') or line.upper().startswith('OPTIONS:'):
            parts = line.split(':', 1)
            if len(parts) == 2:
                key = parts[0].strip().upper()
                value = parts[1].strip()
                
                if key == 'TYPE':
                    # Save previous question if exists
                    if current_question.get('question_text') and current_question.get('correct_answer'):
                        parsed_questions.append(current_question.copy())
                    
                    # Start new question
                    current_question = {}
                    if value.upper() in ('MCQ', 'MULTIPLE CHOICE'):
                        current_question['type'] = 'mcq'
                    elif value.upper() in ('TF', 'TRUE/FALSE', 'T/F'):
                        current_question['type'] = 'tf'
                    elif value.upper() in ('ID', 'IDENTIFICATION', 'IDENT'):
                        # Skip identification questions - only MCQ/TF allowed
                        current_question = {}
                        continue
                    else:
                        # Default to TF if type is unclear
                        current_question['type'] = 'tf'
                
                elif key == 'Q' or key == 'QUESTION':
                    current_question['question_text'] = value
                
                elif key == 'A' or key == 'ANSWER':
                    current_question['correct_answer'] = value
                
                elif key == 'OPTIONS' or key == 'CHOICES':
                    # Parse comma-separated options
                    current_question['choices'] = [opt.strip() for opt in value.split(',')]
    
    # Don't forget the last question
    if current_question.get('question_text') and current_question.get('correct_answer'):
        parsed_questions.append(current_question.copy())
    
    # Show preview of parsed questions
    print()
    print_subheader(f"Generated {len(parsed_questions)} Questions - Preview")
    
    for i, q in enumerate(parsed_questions, 1):
        q_type = q.get('type', 'unknown').upper()
        q_text = q.get('question_text', 'N/A')
        correct = q.get('correct_answer', 'N/A')
        
        print(f"\n{i}. [{q_type}] {q_text}")
        
        if q.get('choices'):
            for j, choice in enumerate(q['choices']):
                marker = "→" if choice == correct else " "
                print(f"   {marker} {chr(65+j)}) {choice}")
        else:
            print(f"   Answer: {correct}")
    
    print()
    
    # Ask for confirmation
    from cli_utils import get_confirmation
    
    if not get_confirmation("\nDo you want to add these questions to the database? (y/n): "):
        print_info("Questions not added. Cancelling...")
        pause()
        return
    
    # Now add the questions
    print()
    print_info("Adding questions to database...")
    added_count = 0
    failed_count = 0
    
    for q_data in parsed_questions:
        success = _add_parsed_question(material_id, q_data)
        if success:
            added_count += 1
        else:
            failed_count += 1
    
    print()
    print_subheader("Complete")
    print(f"✓ Successfully added: {added_count} questions")
    if failed_count > 0:
        print(f"✗ Failed to add: {failed_count} questions")
    
    pause()


def _add_parsed_question(material_id: int, question_data: dict) -> bool:
    """Helper to add a parsed question to the database."""
    try:
        q_type = question_data.get('type', '').strip().lower()
        q_text = question_data.get('question_text', '').strip()
        correct = question_data.get('correct_answer', '').strip()
        choices = question_data.get('choices')
        
        # Basic validation
        if not q_text or not correct:
            return False
        
        # STRICT: Only allow MCQ and TF
        if q_type not in ('mcq', 'tf'):
            return False
        
        # Validate MCQ has EXACTLY 4 choices
        if q_type == 'mcq':
            if not choices or len(choices) != 4:
                return False
            
            # Clean and normalize choices and correct answer
            cleaned_choices = [c.strip() for c in choices]
            cleaned_correct = correct.strip()
            
            # Check if correct answer matches any choice (case-insensitive, trimmed)
            found_match = False
            for i, choice in enumerate(cleaned_choices):
                if choice.lower() == cleaned_correct.lower():
                    # Use the exact choice text as the correct answer
                    correct = choice
                    found_match = True
                    break
            
            if not found_match:
                # Last resort: check if any choice contains the answer or vice versa
                for choice in cleaned_choices:
                    if cleaned_correct.lower() in choice.lower() or choice.lower() in cleaned_correct.lower():
                        correct = choice
                        found_match = True
                        break
            
            if not found_match:
                return False
            
            # Update choices to use cleaned versions
            choices = cleaned_choices
        
        # Validate TF answer is true/false
        if q_type == 'tf':
            if correct.lower() not in ('true', 'false'):
                return False
            correct = correct.lower()
            choices = None  # TF questions don't store choices
        
        result = create_question(
            material_id=material_id,
            question_type=q_type,
            question_text=q_text,
            correct_answer=correct,
            choices=choices
        )
        
        return result.get('success', False)
    
    except Exception:
        return False
