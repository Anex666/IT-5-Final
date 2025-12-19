"""
CLI Utilities Module - Console UI helpers
Console-Based Reviewer System
"""

import os
import sys


def clear_screen():
    """Clear the console screen."""
    os.system('cls' if os.name == 'nt' else 'clear')


def print_header(title: str, width: int = 60):
    """Print a formatted header."""
    print("\n" + "=" * width)
    print(f" {title.center(width - 2)} ")
    print("=" * width)


def print_subheader(title: str, width: int = 60):
    """Print a formatted subheader."""
    print("\n" + "-" * width)
    print(f" {title} ")
    print("-" * width)


def print_menu(options: list, title: str = "Menu"):
    """
    Print a numbered menu.
    
    Args:
        options: List of menu options (strings)
        title: Menu title
    """
    print_subheader(title)
    for i, option in enumerate(options, 1):
        print(f"  [{i}] {option}")
    print()


def get_choice(max_choice: int, prompt: str = "Enter your choice: ") -> int:
    """
    Get a valid menu choice from user.
    
    Args:
        max_choice: Maximum valid option number
        prompt: Input prompt
    
    Returns:
        Valid choice number, or -1 if invalid
    """
    try:
        choice = input(prompt).strip()
        if not choice:
            return -1
        num = int(choice)
        if 1 <= num <= max_choice:
            return num
        print(f"Please enter a number between 1 and {max_choice}.")
        return -1
    except ValueError:
        print("Invalid input. Please enter a number.")
        return -1


def get_input(prompt: str, required: bool = True, password: bool = False) -> str:
    """
    Get text input from user.
    
    Args:
        prompt: Input prompt
        required: Whether input is required
        password: Whether to hide input (for passwords)
    
    Returns:
        User input string
    """
    while True:
        if password:
            try:
                import getpass
                value = getpass.getpass(prompt)
            except Exception:
                value = input(prompt)
        else:
            value = input(prompt)
        
        if value.strip() or not required:
            return value.strip()
        print("This field is required. Please try again.")


def get_confirmation(prompt: str = "Are you sure? (y/n): ") -> bool:
    """Get yes/no confirmation from user."""
    while True:
        response = input(prompt).strip().lower()
        if response in ('y', 'yes'):
            return True
        if response in ('n', 'no'):
            return False
        print("Please enter 'y' or 'n'.")


def print_table(headers: list, rows: list, col_widths: list = None):
    """
    Print a simple table.
    
    Args:
        headers: List of column headers
        rows: List of row data (each row is a list)
        col_widths: Optional list of column widths
    """
    if not col_widths:
        # Auto-calculate widths
        col_widths = []
        for i in range(len(headers)):
            max_width = len(str(headers[i]))
            for row in rows:
                if i < len(row):
                    max_width = max(max_width, len(str(row[i])))
            col_widths.append(min(max_width + 2, 40))
    
    # Print header
    header_line = " | ".join(str(h).ljust(w)[:w] for h, w in zip(headers, col_widths))
    print(header_line)
    print("-" * len(header_line))
    
    # Print rows
    for row in rows:
        row_line = " | ".join(str(r).ljust(w)[:w] for r, w in zip(row, col_widths))
        print(row_line)


def print_success(message: str):
    """Print a success message."""
    print(f"\n✓ {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"\n✗ Error: {message}")


def print_warning(message: str):
    """Print a warning message."""
    print(f"\n⚠ {message}")


def print_info(message: str):
    """Print an info message."""
    print(f"\nℹ {message}")


def pause(message: str = "Press Enter to continue..."):
    """Pause and wait for user to press Enter."""
    input(f"\n{message}")


def print_progress_bar(current: int, total: int, width: int = 30, prefix: str = ""):
    """
    Print a simple progress bar.
    
    Args:
        current: Current progress value
        total: Total value
        width: Width of the bar
        prefix: Optional prefix text
    """
    if total == 0:
        percentage = 0
    else:
        percentage = current / total
    
    filled = int(width * percentage)
    bar = "█" * filled + "░" * (width - filled)
    percent_str = f"{percentage * 100:.1f}%"
    
    print(f"\r{prefix}[{bar}] {percent_str} ({current}/{total})", end="", flush=True)


def format_datetime(dt_string: str) -> str:
    """Format a datetime string for display."""
    if not dt_string:
        return "N/A"
    
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
        return dt.strftime("%Y-%m-%d %H:%M")
    except Exception:
        return dt_string[:16] if len(dt_string) > 16 else dt_string


def truncate_text(text: str, max_length: int = 50) -> str:
    """Truncate text with ellipsis if too long."""
    if not text:
        return ""
    if len(text) <= max_length:
        return text
    return text[:max_length - 3] + "..."


def display_material_content(content: str, max_lines: int = 20):
    """
    Display material content with pagination.
    
    Args:
        content: Text content to display
        max_lines: Maximum lines to show at once
    """
    lines = content.split('\n')
    
    if len(lines) <= max_lines:
        print(content)
        return
    
    # Paginate
    page = 0
    total_pages = (len(lines) + max_lines - 1) // max_lines
    
    while True:
        clear_screen()
        start = page * max_lines
        end = min(start + max_lines, len(lines))
        
        print(f"\n--- Content (Page {page + 1}/{total_pages}) ---\n")
        print('\n'.join(lines[start:end]))
        print(f"\n--- Page {page + 1}/{total_pages} ---")
        
        if total_pages == 1:
            break
        
        print("\n[N]ext | [P]revious | [Q]uit viewing")
        choice = input("> ").strip().lower()
        
        if choice in ('n', 'next') and page < total_pages - 1:
            page += 1
        elif choice in ('p', 'prev', 'previous') and page > 0:
            page -= 1
        elif choice in ('q', 'quit', 'exit'):
            break
