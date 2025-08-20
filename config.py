# Configuration file for Local LLM Chat Application

import os
from dotenv import load_dotenv

# Load environment variables from standard .env (if present)
load_dotenv()
# Also load from config.env fallback to avoid dotfile constraints in some environments
load_dotenv("config.env")
load_dotenv(os.path.join("instance", "config.env"))

# Ollama Configuration
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
MODEL_NAME = os.getenv("MODEL_NAME", "gemma3:12b")  # Using Gemma 3 12B model

# Database Configuration
# Prefer DATABASE_URL from environment (e.g., Neon: postgresql://.../db?sslmode=require)
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///local_llm_chat.db")

# Application Configuration
UPLOAD_FOLDER = "uploads"
CHAT_HISTORY_FILE = "chat_history.json"  # Fallback for JSON storage
MAX_CONTEXT_MESSAGES = 10  # Number of previous messages to include in context
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB max file size

# Supported file types for upload
SUPPORTED_FILE_TYPES = [
    '.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.csv',
    '.xml', '.yaml', '.yml', '.toml', '.ini', '.cfg', '.conf',
    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp',
    '.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx'
]

# Server Configuration
HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5000"))
DEBUG = os.getenv("DEBUG", "True").lower() == "true"

# Model Configuration
DEFAULT_TEMPERATURE = float(os.getenv("DEFAULT_TEMPERATURE", "0.7"))
DEFAULT_TOP_P = float(os.getenv("DEFAULT_TOP_P", "0.9"))
DEFAULT_TOP_K = int(os.getenv("DEFAULT_TOP_K", "40"))