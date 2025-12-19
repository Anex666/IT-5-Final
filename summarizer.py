"""
Summarizer Module - LLM-powered text summarization using LangChain
Console-Based Reviewer System

Uses OllamaLLM for local LLM inference and RecursiveCharacterTextSplitter
for handling large documents.
"""

from langchain_ollama import OllamaLLM
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Default Ollama model - change this if you have a different model installed
DEFAULT_MODEL = "llama3"

# Text splitter configuration
CHUNK_SIZE = 4000
CHUNK_OVERLAP = 200


def get_llm(model_name: str = None) -> OllamaLLM:
    """
    Get an OllamaLLM instance.
    
    Args:
        model_name: Name of the Ollama model to use (default: llama2)
    
    Returns:
        OllamaLLM instance
    """
    model = model_name or DEFAULT_MODEL
    return OllamaLLM(model=model)


def split_text(text: str, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP) -> list:
    """
    Split large text into manageable chunks.
    
    Args:
        text: Text to split
        chunk_size: Maximum size of each chunk
        chunk_overlap: Overlap between chunks for context continuity
    
    Returns:
        List of text chunks
    """
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", " ", ""]
    )
    
    return splitter.split_text(text)


def summarize_text(text: str, model_name: str = None) -> dict:
    """
    Generate a summary of the provided text using OllamaLLM.
    
    For large texts, the content is split into chunks and each chunk
    is summarized, then combined into a final summary.
    
    Args:
        text: Text to summarize
        model_name: Optional Ollama model name
    
    Returns:
        dict with success status and summary/message
    """
    if not text or not text.strip():
        return {"success": False, "message": "No text provided for summarization.", "summary": None}
    
    try:
        llm = get_llm(model_name)
        
        # Split text if it's too large
        chunks = split_text(text)
        
        if len(chunks) == 1:
            # Single chunk - direct summarization
            prompt = f"""Please provide a comprehensive summary of the following text. 
Focus on the key concepts, main ideas, and important details that would be helpful for studying.

Text:
{chunks[0]}

Summary:"""
            
            summary = llm.invoke(prompt)
            
        else:
            # Multiple chunks - summarize each, then combine
            print(f"  Processing {len(chunks)} text chunks...")
            chunk_summaries = []
            
            for i, chunk in enumerate(chunks):
                print(f"  Summarizing chunk {i+1}/{len(chunks)}...")
                
                prompt = f"""Summarize the following text excerpt concisely, focusing on key points:

Text:
{chunk}

Summary:"""
                
                chunk_summary = llm.invoke(prompt)
                chunk_summaries.append(chunk_summary.strip())
            
            # Combine chunk summaries into final summary
            combined = "\n\n".join(chunk_summaries)
            
            print("  Generating final summary...")
            final_prompt = f"""The following are summaries of different parts of a document. 
Please combine them into a single, coherent summary that captures all the key points:

{combined}

Final Summary:"""
            
            summary = llm.invoke(final_prompt)
        
        return {
            "success": True,
            "message": "Summary generated successfully.",
            "summary": summary.strip()
        }
    
    except Exception as e:
        error_msg = str(e)
        
        # Provide helpful error messages
        if "connection" in error_msg.lower() or "refused" in error_msg.lower():
            return {
                "success": False,
                "message": "Could not connect to Ollama. Make sure Ollama is running (ollama serve).",
                "summary": None
            }
        elif "model" in error_msg.lower() and "not found" in error_msg.lower():
            return {
                "success": False,
                "message": f"Model '{model_name or DEFAULT_MODEL}' not found. Pull it with: ollama pull {model_name or DEFAULT_MODEL}",
                "summary": None
            }
        else:
            return {
                "success": False,
                "message": f"Error during summarization: {error_msg}",
                "summary": None
            }


def generate_quiz_questions(text: str, num_questions: int = 5, model_name: str = None) -> dict:
    """
    Generate quiz questions from text using the LLM.
    
    Args:
        text: Source text to generate questions from
        num_questions: Number of questions to generate
        model_name: Optional Ollama model name
    
    Returns:
        dict with success status and questions/message
    """
    if not text or not text.strip():
        return {"success": False, "message": "No text provided.", "questions": None}
    
    try:
        llm = get_llm(model_name)
        
        # If text is too long, use summary or first chunk
        chunks = split_text(text)
        source_text = chunks[0] if len(chunks) > 1 else text
        
        prompt = f"""Based on the following text, generate EXACTLY {num_questions} quiz questions. Do not generate more or less.

IMPORTANT: You must generate exactly {num_questions} questions, no more and no less.

Generate ONLY these types of questions:
- Multiple choice questions (with EXACTLY 4 options, mark correct answer)
- True/False questions

DO NOT generate identification or fill-in-the-blank questions.

Format EACH question STRICTLY as follows (one question per block):
TYPE: [MCQ/TF]
Q: [question text]
A: [correct answer]
OPTIONS: [for MCQ only, comma-separated 4 options including the correct answer]

Example format for MCQ:
TYPE: MCQ
Q: What is Python?
A: A programming language
A: A programming language
OPTIONS: A programming language, A snake, A math tool, A database

Example format for True/False:
TYPE: TF
Q: Python is a compiled language
A: false

Text:
{source_text}

Now generate EXACTLY {num_questions} questions (mix of MCQ and TF only) following the format above:

Questions:"""
        
        response = llm.invoke(prompt)
        
        return {
            "success": True,
            "message": "Questions generated successfully.",
            "questions": response.strip()
        }
    
    except Exception as e:
        return {
            "success": False,
            "message": f"Error generating questions: {str(e)}",
            "questions": None
        }


if __name__ == "__main__":
    # Test the summarizer
    test_text = """
    Machine learning is a subset of artificial intelligence that enables computers to learn 
    from data without being explicitly programmed. There are three main types of machine learning: 
    supervised learning, unsupervised learning, and reinforcement learning.
    
    Supervised learning uses labeled data to train models to make predictions. 
    Unsupervised learning finds patterns in unlabeled data. 
    Reinforcement learning trains agents through trial and error using rewards.
    """
    
    print("Testing summarizer...")
    result = summarize_text(test_text)
    
    if result["success"]:
        print("\nSummary:")
        print(result["summary"])
    else:
        print(f"\nError: {result['message']}")
