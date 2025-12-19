"""
Main Module - Entry point and console menu navigation
Console-Based Reviewer System

A fully offline, console-based reviewer system for students
to import study materials, generate summaries, and take quizzes.
"""

import sys
from db_config import initialize_database
from user_service import register_user, login_user, is_admin
from material_service import (
    create_subject, get_all_subjects, delete_subject, get_subject_by_id,
    create_material, get_all_materials, get_materials_by_subject,
    get_material_by_id, update_material, delete_material,
    save_summary, get_summary
)
from quiz_service import (
    create_question, get_questions_for_material, delete_question,
    get_quiz, check_answer, get_question_count
)
from progress_service import (
    record_quiz_attempt, get_user_attempts, get_user_stats,
    get_subject_progress
)
from summarizer import summarize_text, generate_quiz_questions
from file_reader import read_file_auto, get_manual_text_input
from cli_utils import (
    clear_screen, print_header, print_subheader, print_menu,
    get_choice, get_input, get_confirmation, print_table,
    print_success, print_error, print_info, pause,
    format_datetime, truncate_text, display_material_content
)
from auto_gen_helper import auto_generate_questions_menu
from delete_all_helper import delete_all_questions_menu


# Current logged-in user
current_user = None


# ============== Authentication Menus ==============

def show_welcome_menu():
    """Display welcome menu with login/register options."""
    while True:
        clear_screen()
        print_header("REVIEWER SYSTEM")
        print("A Console-Based Study Material & Quiz System")
        
        options = ["Login", "Register", "Exit"]
        print_menu(options, "Welcome")
        
        choice = get_choice(len(options))
        
        if choice == 1:
            login_menu()
            if current_user:
                return True
        elif choice == 2:
            register_menu()
        elif choice == 3:
            print("\nGoodbye!")
            sys.exit(0)


def login_menu():
    """Handle user login."""
    global current_user
    
    clear_screen()
    print_header("LOGIN")
    
    username = get_input("Username: ")
    password = get_input("Password: ", password=True)
    
    result = login_user(username, password)
    
    if result["success"]:
        current_user = result["user"]
        print_success(result["message"])
        pause()
    else:
        print_error(result["message"])
        pause()


def register_menu():
    """Handle user registration."""
    clear_screen()
    print_header("REGISTER")
    
    print_info("First user registered becomes admin automatically.\n")
    
    username = get_input("Choose a username: ")
    password = get_input("Choose a password (min 4 chars): ", password=True)
    confirm = get_input("Confirm password: ", password=True)
    
    if password != confirm:
        print_error("Passwords do not match.")
        pause()
        return
    
    # Ask for role only if not first user
    from db_config import get_connection
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]
    conn.close()
    
    if user_count > 0:
        print("\nRegister as:")
        print("  [1] Student")
        print("  [2] Admin")
        role_choice = get_choice(2, "Role: ")
        role = 'admin' if role_choice == 2 else 'student'
    else:
        role = 'admin'  # First user is always admin
    
    result = register_user(username, password, role)
    
    if result["success"]:
        print_success(result["message"])
    else:
        print_error(result["message"])
    
    pause()


def logout():
    """Handle user logout."""
    global current_user
    current_user = None
    print_info("Logged out successfully.")
    pause()


# ============== Main User Menu ==============

def main_menu():
    """Display main menu based on user role."""
    while True:
        clear_screen()
        print_header(f"REVIEWER SYSTEM - {current_user['username'].upper()}")
        print(f"Role: {current_user['role'].capitalize()}")
        
        if is_admin(current_user):
            options = [
                "Manage Subjects",
                "Manage Materials",
                "Manage Quiz Questions",
                "Browse Materials",
                "Take a Quiz",
                "My Progress",
                "Logout"
            ]
        else:
            options = [
                "Browse Materials",
                "Take a Quiz",
                "My Progress",
                "Logout"
            ]
        
        print_menu(options, "Main Menu")
        choice = get_choice(len(options))
        
        if is_admin(current_user):
            if choice == 1:
                manage_subjects_menu()
            elif choice == 2:
                manage_materials_menu()
            elif choice == 3:
                manage_questions_menu()
            elif choice == 4:
                browse_materials_menu()
            elif choice == 5:
                take_quiz_menu()
            elif choice == 6:
                my_progress_menu()
            elif choice == 7:
                logout()
                return
        else:
            if choice == 1:
                browse_materials_menu()
            elif choice == 2:
                take_quiz_menu()
            elif choice == 3:
                my_progress_menu()
            elif choice == 4:
                logout()
                return


# ============== Admin: Subject Management ==============

def manage_subjects_menu():
    """Admin menu for managing subjects."""
    while True:
        clear_screen()
        print_header("MANAGE SUBJECTS")
        
        subjects = get_all_subjects()
        
        if subjects:
            print_subheader(f"Current Subjects ({len(subjects)})")
            for s in subjects:
                print(f"  [{s['id']}] {s['name']}")
        else:
            print_info("No subjects created yet.")
        
        options = ["Add Subject", "Delete Subject", "Back"]
        print_menu(options)
        
        choice = get_choice(len(options))
        
        if choice == 1:
            name = get_input("\nSubject name: ")
            result = create_subject(name)
            if result["success"]:
                print_success(result["message"])
            else:
                print_error(result["message"])
            pause()
        
        elif choice == 2:
            if not subjects:
                print_error("No subjects to delete.")
                pause()
                continue
            
            subject_id = int(get_input("\nEnter subject ID to delete: ") or 0)
            if get_confirmation("This will delete all related materials. Continue? "):
                result = delete_subject(subject_id)
                if result["success"]:
                    print_success(result["message"])
                else:
                    print_error(result["message"])
            pause()
        
        elif choice == 3:
            return


# ============== Admin: Material Management ==============

def manage_materials_menu():
    """Admin menu for managing reviewer materials."""
    while True:
        clear_screen()
        print_header("MANAGE MATERIALS")
        
        materials = get_all_materials()
        
        if materials:
            print_subheader(f"All Materials ({len(materials)})")
            headers = ["ID", "Title", "Subject", "Source", "Summary"]
            rows = [
                [m['id'], truncate_text(m['title'], 25), m['subject_name'], 
                 m['source_type'], "Yes" if m['has_summary'] else "No"]
                for m in materials
            ]
            print_table(headers, rows)
        else:
            print_info("No materials uploaded yet.")
        
        options = ["Add Material", "View Material", "Generate Summary", 
                   "Update Material", "Delete Material", "Back"]
        print_menu(options)
        
        choice = get_choice(len(options))
        
        if choice == 1:
            add_material_menu()
        elif choice == 2:
            view_material_menu()
        elif choice == 3:
            generate_summary_menu()
        elif choice == 4:
            update_material_menu()
        elif choice == 5:
            delete_material_menu()
        elif choice == 6:
            return


def add_material_menu():
    """Add a new reviewer material."""
    clear_screen()
    print_header("ADD MATERIAL")
    
    # Check for subjects
    subjects = get_all_subjects()
    if not subjects:
        print_error("Please create a subject first.")
        pause()
        return
    
    # Get title
    title = get_input("Material title: ")
    
    # Select subject
    print_subheader("Select Subject")
    for s in subjects:
        print(f"  [{s['id']}] {s['name']}")
    subject_id = int(get_input("\nSubject ID: ") or 0)
    
    if not get_subject_by_id(subject_id):
        print_error("Invalid subject ID.")
        pause()
        return
    
    # Select source type
    print_subheader("Content Source")
    print("  [1] Upload .txt file")
    print("  [2] Upload .pdf file")
    print("  [3] Upload .docx file")
    print("  [4] Enter text manually")
    
    source_choice = get_choice(4, "\nSource: ")
    
    if source_choice == 4:
        result = get_manual_text_input()
        source_type = "manual"
    else:
        file_path = get_input("\nEnter file path: ")
        result = read_file_auto(file_path)
        source_type = file_path.split('.')[-1].lower() if '.' in file_path else "unknown"
    
    if not result["success"]:
        print_error(result["message"])
        pause()
        return
    
    content = result["content"]
    
    # Create material
    create_result = create_material(
        title=title,
        original_text=content,
        source_type=source_type,
        subject_id=subject_id,
        created_by=current_user['id']
    )
    
    if create_result["success"]:
        print_success(create_result["message"])
        
        # Offer to generate summary
        if get_confirmation("\nGenerate summary now? (y/n): "):
            print_info("Generating summary... This may take a moment.")
            summary_result = summarize_text(content)
            
            if summary_result["success"]:
                save_summary(create_result["id"], summary_result["summary"])
                print_success("Summary generated and saved!")
            else:
                print_error(summary_result["message"])
    else:
        print_error(create_result["message"])
    
    pause()


def view_material_menu():
    """View a material's details."""
    material_id = int(get_input("\nEnter material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    clear_screen()
    print_header(f"MATERIAL: {material['title']}")
    
    print(f"\nSubject: {material['subject_name']}")
    print(f"Source: {material['source_type']}")
    print(f"Created: {format_datetime(material['created_at'])}")
    
    # Check for summary
    summary = get_summary(material_id)
    
    print_subheader("Options")
    print("  [1] View Original Content")
    if summary:
        print("  [2] View Summary")
    print("  [3] Back")
    
    view_choice = get_choice(3)
    
    if view_choice == 1:
        clear_screen()
        print_header("ORIGINAL CONTENT")
        display_material_content(material['original_text'])
    elif view_choice == 2 and summary:
        clear_screen()
        print_header("SUMMARY")
        print(summary['summary_text'])
    
    pause()


def generate_summary_menu():
    """Generate a summary for a material."""
    material_id = int(get_input("\nEnter material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    # Check if summary exists
    existing = get_summary(material_id)
    if existing:
        if not get_confirmation("Summary already exists. Regenerate? "):
            return
    
    print_info(f"Generating summary for '{material['title']}'...")
    print_info("This may take a few moments depending on text length.")
    
    result = summarize_text(material['original_text'])
    
    if result["success"]:
        save_summary(material_id, result["summary"])
        print_success("Summary generated and saved!")
        print_subheader("Generated Summary")
        print(result["summary"])
    else:
        print_error(result["message"])
    
    pause()


def update_material_menu():
    """Update an existing material."""
    material_id = int(get_input("\nEnter material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    print_info(f"Current title: {material['title']}")
    new_title = get_input("New title (leave blank to keep): ", required=False)
    
    if new_title:
        result = update_material(material_id, title=new_title)
        if result["success"]:
            print_success(result["message"])
        else:
            print_error(result["message"])
    else:
        print_info("No changes made.")
    
    pause()


def delete_material_menu():
    """Delete a material."""
    material_id = int(get_input("\nEnter material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    print_info(f"Material: {material['title']}")
    if get_confirmation("Delete this material and all related data? "):
        result = delete_material(material_id)
        if result["success"]:
            print_success(result["message"])
        else:
            print_error(result["message"])
    
    pause()


# ============== Admin: Quiz Question Management ==============

def manage_questions_menu():
    """Admin menu for managing quiz questions."""
    while True:
        clear_screen()
        print_header("MANAGE QUIZ QUESTIONS")
        
        # Show materials with question counts
        materials = get_all_materials()
        
        if materials:
            print_subheader("Materials & Question Count")
            headers = ["ID", "Title", "Subject", "Questions"]
            rows = [
                [m['id'], truncate_text(m['title'], 30), m['subject_name'], 
                 get_question_count(m['id'])]
                for m in materials
            ]
            print_table(headers, rows)
        else:
            print_info("No materials available. Add materials first.")
            pause()
            return
        
        options = ["Add Question", "Auto-Generate Questions", "View Questions", "Delete Question", "Delete All Questions", "Back"]
        print_menu(options)
        
        choice = get_choice(len(options))
        
        if choice == 1:
            add_question_menu()
        elif choice == 2:
            auto_generate_questions_menu()
        elif choice == 3:
            view_questions_menu()
        elif choice == 4:
            delete_question_menu()
        elif choice == 5:
            delete_all_questions_menu()
        elif choice == 6:
            return


def add_question_menu():
    """Add a new quiz question."""
    clear_screen()
    print_header("ADD QUESTION")
    
    material_id = int(get_input("Material ID: ") or 0)
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    print_info(f"Adding question for: {material['title']}")
    
    # Select question type
    print_subheader("Question Type")
    print("  [1] Multiple Choice (MCQ)")
    print("  [2] True/False")
    
    type_choice = get_choice(2, "\nType: ")
    
    if type_choice == 1:
        question_type = 'mcq'
    elif type_choice == 2:
        question_type = 'tf'
    else:
        return
    
    # Get question text
    question_text = get_input("\nQuestion: ")
    
    # Get answer based on type
    if question_type == 'mcq':
        print_info("Enter 4 choices:")
        choices = []
        for i in range(4):
            choices.append(get_input(f"  Choice {i+1}: "))
        
        print("\nWhich is correct? (1-4)")
        correct_idx = get_choice(4, "Correct: ") - 1
        correct_answer = choices[correct_idx]
    
    elif question_type == 'tf':
        print("\nCorrect answer: [1] True  [2] False")
        tf_choice = get_choice(2, "Answer: ")
        correct_answer = 'true' if tf_choice == 1 else 'false'
        choices = None
    
    # Create question
    result = create_question(
        material_id=material_id,
        question_type=question_type,
        question_text=question_text,
        correct_answer=correct_answer,
        choices=choices
    )
    
    if result["success"]:
        print_success(result["message"])
    else:
        print_error(result["message"])
    
    pause()


def view_questions_menu():
    """View questions for a material."""
    material_id = int(get_input("\nMaterial ID: ") or 0)
    questions = get_questions_for_material(material_id)
    
    if not questions:
        print_info("No questions found for this material.")
        pause()
        return
    
    clear_screen()
    print_header(f"QUESTIONS (Material #{material_id})")
    
    for i, q in enumerate(questions, 1):
        print(f"\n{i}. [ID: {q['id']}] [{q['question_type'].upper()}] {q['question_text']}")
        if q['choices']:
            for j, choice in enumerate(q['choices']):
                marker = "→" if choice == q['correct_answer'] else " "
                print(f"   {marker} {chr(65+j)}) {choice}")
        else:
            print(f"   Answer: {q['correct_answer']}")
    
    pause()


def delete_question_menu():
    """Delete a quiz question."""
    question_id = int(get_input("\nQuestion ID: ") or 0)
    
    if get_confirmation("Delete this question? "):
        result = delete_question(question_id)
        if result["success"]:
            print_success(result["message"])
        else:
            print_error(result["message"])
    
    pause()


# ============== Student: Browse Materials ==============

def browse_materials_menu():
    """Browse available reviewer materials."""
    while True:
        clear_screen()
        print_header("BROWSE MATERIALS")
        
        subjects = get_all_subjects()
        
        if not subjects:
            print_info("No subjects available yet.")
            pause()
            return
        
        print_subheader("Select Subject")
        for s in subjects:
            material_count = len(get_materials_by_subject(s['id']))
            print(f"  [{s['id']}] {s['name']} ({material_count} materials)")
        print(f"  [0] All Subjects")
        print(f"  [B] Back")
        
        choice = get_input("\nChoice: ").strip().upper()
        
        if choice == 'B':
            return
        
        try:
            subject_id = int(choice)
        except ValueError:
            continue
        
        if subject_id == 0:
            materials = get_all_materials()
        else:
            materials = get_materials_by_subject(subject_id)
        
        if not materials:
            print_info("No materials in this category.")
            pause()
            continue
        
        # Show materials
        clear_screen()
        subject_name = get_subject_by_id(subject_id)['name'] if subject_id > 0 else "All Subjects"
        print_header(f"MATERIALS: {subject_name}")
        
        headers = ["ID", "Title", "Summary"]
        rows = [
            [m['id'], truncate_text(m['title'], 35), 
             "Available" if m['has_summary'] else "Not Generated"]
            for m in materials
        ]
        print_table(headers, rows)
        
        print_subheader("Options")
        print("  Enter material ID to view, or [B] to go back")
        
        view_choice = get_input("\nChoice: ").strip().upper()
        
        if view_choice == 'B':
            continue
        
        try:
            material_id = int(view_choice)
            view_student_material(material_id)
        except ValueError:
            pass


def view_student_material(material_id: int):
    """Student view of a material."""
    material = get_material_by_id(material_id)
    
    if not material:
        print_error("Material not found.")
        pause()
        return
    
    while True:
        clear_screen()
        print_header(f"📚 {material['title']}")
        print(f"\nSubject: {material['subject_name']}")
        
        summary = get_summary(material_id)
        question_count = get_question_count(material_id)
        
        options = ["View Summary" if summary else "Summary Not Available"]
        options.append(f"Take Quiz ({question_count} questions)" if question_count > 0 else "No Quiz Available")
        options.append("View Original Text")
        options.append("Back")
        
        print_menu(options)
        choice = get_choice(len(options))
        
        if choice == 1 and summary:
            clear_screen()
            print_header("SUMMARY")
            print(summary['summary_text'])
            pause()
        
        elif choice == 2 and question_count > 0:
            take_quiz_for_material(material_id)
        
        elif choice == 3:
            clear_screen()
            print_header("ORIGINAL CONTENT")
            display_material_content(material['original_text'])
            pause()
        
        elif choice == len(options):
            return


# ============== Student: Take Quiz ==============

def take_quiz_menu():
    """Select a material to take its quiz."""
    clear_screen()
    print_header("TAKE A QUIZ")
    
    # Show materials with quizzes
    materials = get_all_materials()
    available = [(m, get_question_count(m['id'])) for m in materials]
    available = [(m, c) for m, c in available if c > 0]
    
    if not available:
        print_info("No quizzes available yet.")
        pause()
        return
    
    print_subheader("Available Quizzes")
    headers = ["ID", "Title", "Subject", "Questions"]
    rows = [[m['id'], truncate_text(m['title'], 30), m['subject_name'], count] 
            for m, count in available]
    print_table(headers, rows)
    
    try:
        material_id = int(get_input("\nEnter material ID to start quiz: ") or 0)
    except ValueError:
        print_error("Invalid input. Please enter a valid material ID number.")
        pause()
        return
    
    if material_id:
        take_quiz_for_material(material_id)


def take_quiz_for_material(material_id: int):
    """Take a quiz for a specific material."""
    questions = get_quiz(material_id, shuffle=True)
    
    if not questions:
        # Auto-generate questions if none exist
        material = get_material_by_id(material_id)
        
        if not material:
            print_error("Material not found.")
            pause()
            return
        
        print_info(f"No questions available for '{material['title']}'.")
        print_info("Generating quiz questions automatically using AI...")
        print()
        
        # Check if summary exists, prefer summary for question generation
        summary = get_summary(material_id)
        if summary:
            source_text = summary['summary_text']
            print_info("Using summary for question generation...")
        else:
            source_text = material['original_text']
            print_info("Using original text for question generation...")
        
        # Generate 5 questions by default
        print_info("Generating 5 questions... This may take a moment.")
        print()
        
        from auto_gen_helper import _add_parsed_question
        result = generate_quiz_questions(source_text, 5)
        
        if not result["success"]:
            print_error(f"Failed to generate questions: {result['message']}")
            print_error("Cannot take quiz without questions.")
            pause()
            return
        
        # Parse and add questions
        questions_text = result["questions"]
        added_count = 0
        
        lines = questions_text.split('\n')
        current_question = {}
        
        for line in lines:
            line = line.strip()
            if not line:
                continue
            
            if line.upper().startswith('TYPE:') or line.upper().startswith('Q:') or line.upper().startswith('A:') or line.upper().startswith('OPTIONS:'):
                parts = line.split(':', 1)
                if len(parts) == 2:
                    key = parts[0].strip().upper()
                    value = parts[1].strip()
                    
                    if key == 'TYPE':
                        if current_question.get('question_text') and current_question.get('correct_answer'):
                            if _add_parsed_question(material_id, current_question):
                                added_count += 1
                        
                        current_question = {}
                        if value.upper() in ('MCQ', 'MULTIPLE CHOICE'):
                            current_question['type'] = 'mcq'
                        elif value.upper() in ('TF', 'TRUE/FALSE', 'T/F'):
                            current_question['type'] = 'tf'
                        elif value.upper() in ('ID', 'IDENTIFICATION', 'IDENT'):
                            current_question['type'] = 'identification'
                        else:
                            current_question['type'] = 'identification'
                    
                    elif key == 'Q' or key == 'QUESTION':
                        current_question['question_text'] = value
                    
                    elif key == 'A' or key == 'ANSWER':
                        current_question['correct_answer'] = value
                    
                    elif key == 'OPTIONS' or key == 'CHOICES':
                        current_question['choices'] = [opt.strip() for opt in value.split(',')]
        
        # Don't forget the last question
        if current_question.get('question_text') and current_question.get('correct_answer'):
            if _add_parsed_question(material_id, current_question):
                added_count += 1
        
        print_success(f"Generated and added {added_count} questions!")
        print()
        
        if added_count == 0:
            print_error("No valid questions were generated. Cannot start quiz.")
            pause()
            return
        
        # Fetch the newly created questions
        questions = get_quiz(material_id, shuffle=True)
        
        if not questions:
            print_error("Failed to retrieve generated questions.")
            pause()
            return
    
    material = get_material_by_id(material_id)
    
    clear_screen()
    print_header(f"QUIZ: {material['title']}")
    print(f"\nTotal Questions: {len(questions)}")
    print_info("Answer each question. Your results will be shown at the end.\n")
    
    if not get_confirmation("Ready to start? "):
        return
    
    user_answers = {}
    
    for i, q in enumerate(questions, 1):
        clear_screen()
        print_header(f"Question {i}/{len(questions)}")
        print(f"\n[{q['question_type'].upper()}] {q['question_text']}\n")
        
        if q['question_type'] == 'mcq':
            # Validate MCQ has choices
            if not q.get('choices') or len(q['choices']) == 0:
                print_error("This question has no choices. Skipping...")
                pause()
                continue
            
            for j, choice in enumerate(q['choices']):
                print(f"  {chr(65+j)}) {choice}")
            
            max_choice = chr(65 + len(q['choices']) - 1)
            while True:
                answer = get_input(f"\nYour answer (A-{max_choice}): ").strip().upper()
                if answer and len(answer) == 1 and 'A' <= answer <= max_choice:
                    idx = ord(answer) - 65
                    if idx < len(q['choices']):
                        user_answers[q['id']] = q['choices'][idx]
                        break
                print(f"Please enter a letter from A to {max_choice}.")
        
        elif q['question_type'] == 'tf':
            print("  A) True")
            print("  B) False")
            
            while True:
                answer = get_input("\nYour answer (A or B): ").strip().upper()
                if answer in ['A', 'B', 'TRUE', 'FALSE', 'T', 'F']:
                    if answer in ['A', 'TRUE', 'T']:
                        user_answers[q['id']] = 'true'
                    else:
                        user_answers[q['id']] = 'false'
                    break
                print("Please enter A (True) or B (False).")
        
        else:
            # Unsupported question type (e.g., old identification questions)
            print_error(f"Unsupported question type: {q['question_type']}. Skipping...")
            pause()
            continue
    
    # Grade the quiz
    clear_screen()
    print_header("QUIZ RESULTS")
    
    score = 0
    print()
    
    for i, q in enumerate(questions, 1):
        result = check_answer(q['id'], user_answers.get(q['id'], ''))
        
        if result['is_correct']:
            score += 1
            status = "✓ Correct"
        else:
            status = f"✗ Incorrect (Answer: {result['correct_answer']})"
        
        print(f"{i}. {truncate_text(q['question_text'], 50)}")
        print(f"   Your answer: {user_answers.get(q['id'], 'N/A')}")
        print(f"   {status}\n")
    
    total = len(questions)
    percentage = round((score / total) * 100, 1)
    
    print_subheader("FINAL SCORE")
    print(f"\n   {score}/{total} ({percentage}%)")
    
    if percentage >= 90:
        print("   Excellent! 🌟")
    elif percentage >= 75:
        print("   Good job! 👍")
    elif percentage >= 60:
        print("   Keep practicing! 📚")
    else:
        print("   Review the material and try again! 💪")
    
    # Record attempt
    record_quiz_attempt(current_user['id'], material_id, score, total)
    
    pause()


# ============== Student: Progress Dashboard ==============

def my_progress_menu():
    """Display student progress dashboard."""
    clear_screen()
    print_header("MY PROGRESS")
    
    stats = get_user_stats(current_user['id'])
    
    if stats['total_attempts'] == 0:
        print_info("No quiz attempts yet. Take some quizzes to track your progress!")
        pause()
        return
    
    # Overall stats
    print_subheader("Overall Statistics")
    print(f"  Total Quiz Attempts: {stats['total_attempts']}")
    print(f"  Total Questions Answered: {stats['total_questions']}")
    print(f"  Correct Answers: {stats['total_correct']}")
    print(f"  Average Score: {stats['avg_percentage']}%")
    print(f"  Best Score: {stats['best_percentage']}%")
    print(f"  Subjects Studied: {stats['subjects_studied']}")
    
    # Subject breakdown
    subject_progress = get_subject_progress(current_user['id'])
    if subject_progress:
        print_subheader("Progress by Subject")
        headers = ["Subject", "Attempts", "Avg %", "Best %"]
        rows = [
            [p['subject'], p['attempts'], f"{p['avg_percentage']}%", f"{p['best_percentage']}%"]
            for p in subject_progress
        ]
        print_table(headers, rows)
    
    # Recent attempts
    attempts = get_user_attempts(current_user['id'], limit=10)
    if attempts:
        print_subheader("Recent Attempts")
        headers = ["Date", "Material", "Score", "%"]
        rows = [
            [format_datetime(a['taken_at']), truncate_text(a['material_title'], 25),
             f"{a['score']}/{a['total_questions']}", f"{a['percentage']}%"]
            for a in attempts
        ]
        print_table(headers, rows)
    
    pause()


# ============== Main Entry Point ==============

def main():
    """Main entry point."""
    # Initialize database
    initialize_database()
    
    while True:
        # Show welcome/login menu
        show_welcome_menu()
        
        # Show main menu based on role
        if current_user:
            main_menu()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        sys.exit(0)
