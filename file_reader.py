"""
File Reader Module - Read content from various file formats
Console-Based Reviewer System

Supports: .txt, .pdf, .docx, and manual text input
"""

import os


def read_txt_file(file_path: str) -> dict:
    """
    Read content from a text file.
    
    Args:
        file_path: Path to the .txt file
    
    Returns:
        dict with success status and content/message
    """
    try:
        if not os.path.exists(file_path):
            return {"success": False, "message": f"File not found: {file_path}", "content": None}
        
        if not file_path.lower().endswith('.txt'):
            return {"success": False, "message": "File must be a .txt file.", "content": None}
        
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        if not content.strip():
            return {"success": False, "message": "File is empty.", "content": None}
        
        return {"success": True, "message": "File read successfully.", "content": content}
    
    except Exception as e:
        return {"success": False, "message": f"Error reading file: {str(e)}", "content": None}


def read_pdf_file(file_path: str) -> dict:
    """
    Read content from a PDF file using PyPDF2.
    
    Args:
        file_path: Path to the .pdf file
    
    Returns:
        dict with success status and content/message
    """
    try:
        if not os.path.exists(file_path):
            return {"success": False, "message": f"File not found: {file_path}", "content": None}
        
        if not file_path.lower().endswith('.pdf'):
            return {"success": False, "message": "File must be a .pdf file.", "content": None}
        
        try:
            from PyPDF2 import PdfReader
        except ImportError:
            return {"success": False, "message": "PyPDF2 is not installed. Run: pip install PyPDF2", "content": None}
        
        reader = PdfReader(file_path)
        content = ""
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                content += text + "\n"
        
        if not content.strip():
            return {"success": False, "message": "Could not extract text from PDF.", "content": None}
        
        return {"success": True, "message": "PDF read successfully.", "content": content.strip()}
    
    except Exception as e:
        return {"success": False, "message": f"Error reading PDF: {str(e)}", "content": None}


def read_docx_file(file_path: str) -> dict:
    """
    Read content from a Word document using python-docx.
    
    Args:
        file_path: Path to the .docx file
    
    Returns:
        dict with success status and content/message
    """
    try:
        if not os.path.exists(file_path):
            return {"success": False, "message": f"File not found: {file_path}", "content": None}
        
        if not file_path.lower().endswith('.docx'):
            return {"success": False, "message": "File must be a .docx file.", "content": None}
        
        try:
            from docx import Document
        except ImportError:
            return {"success": False, "message": "python-docx is not installed. Run: pip install python-docx", "content": None}
        
        doc = Document(file_path)
        content = ""
        
        for paragraph in doc.paragraphs:
            if paragraph.text:
                content += paragraph.text + "\n"
        
        if not content.strip():
            return {"success": False, "message": "Document is empty.", "content": None}
        
        return {"success": True, "message": "Document read successfully.", "content": content.strip()}
    
    except Exception as e:
        return {"success": False, "message": f"Error reading document: {str(e)}", "content": None}


def read_file_auto(file_path: str) -> dict:
    """
    Automatically detect file type and read content.
    
    Args:
        file_path: Path to the file
    
    Returns:
        dict with success status and content/message
    """
    if not os.path.exists(file_path):
        return {"success": False, "message": f"File not found: {file_path}", "content": None}
    
    ext = os.path.splitext(file_path)[1].lower()
    
    if ext == '.txt':
        return read_txt_file(file_path)
    elif ext == '.pdf':
        return read_pdf_file(file_path)
    elif ext == '.docx':
        return read_docx_file(file_path)
    else:
        return {"success": False, "message": f"Unsupported file type: {ext}. Use .txt, .pdf, or .docx", "content": None}


def get_manual_text_input() -> dict:
    """
    Get text content from manual input (simulated OCR/extracted text).
    
    Returns:
        dict with success status and content/message
    """
    print("\n--- Manual Text Input ---")
    print("Enter/paste your text below. Type 'END' on a new line when done:")
    
    lines = []
    while True:
        try:
            line = input()
            if line.strip().upper() == 'END':
                break
            lines.append(line)
        except EOFError:
            break
    
    content = '\n'.join(lines)
    
    if not content.strip():
        return {"success": False, "message": "No text entered.", "content": None}
    
    return {"success": True, "message": "Text captured successfully.", "content": content}
