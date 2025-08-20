# Local LLM Chat - Gemma 3 12B

A ChatGPT-like web interface for running the Gemma 3 12B model locally using Ollama. Features include user authentication, chat history, file upload functionality, streaming responses, and database storage.

## Features

- 🔐 **User Authentication**: Secure login/signup system with user-specific data
- 🤖 **Local AI Chat**: Run Gemma 3 12B model locally using Ollama
- 💬 **Chat History**: Persistent chat sessions with database storage (user-specific)
- 📁 **File Upload**: Upload and analyze text files (txt, md, py, js, html, css, json, csv)
- ⚡ **Streaming Responses**: Real-time streaming of AI responses
- 🎨 **Modern UI**: Clean, responsive interface similar to ChatGPT
- 💾 **Database Storage**: PostgreSQL or SQLite database for reliable data storage
- 🔧 **Easy Configuration**: Simple config file for customization

## Prerequisites

1. **Python 3.7+** installed on your system
2. **Ollama** installed and running locally
3. **Gemma 3 12B model** pulled in Ollama
4. **Database**: Neon PostgreSQL (recommended) or SQLite (for development)

## Installation

### 1. Install Ollama

Visit [ollama.ai](https://ollama.ai) and download the installer for your operating system.

### 2. Pull the Gemma 3 12B Model

Open a terminal and run:

```bash
ollama pull gemma3:12b
```

### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Database

Choose one:

#### Option A: Neon PostgreSQL (Recommended)
1. Create a Neon project and database, then copy the connection string
   - Format: `postgresql://<user>:<password>@<neon-host>/<database>?sslmode=require`
2. In the project root, edit `config.env` and set:
   ```ini
   DATABASE_URL=postgresql://<user>:<password>@<neon-host>/<database>?sslmode=require
   ```
3. Initialize tables in Neon:
   ```bash
   python init_db.py
   ```

#### Option B: SQLite (Development)
No extra setup. The default is:
```ini
DATABASE_URL=sqlite:///local_llm_chat.db
```
Initialize tables:
```bash
python init_db.py
```

### 5. Admin Portal Setup

The application includes an admin portal to view and manage users. To access it, you must first grant admin privileges to a user.

1.  **Start the application**:
    ```bash
    python app.py
    ```
2.  **Sign Up**: Navigate to the application in your browser (e.g., `http://127.0.0.1:5000`) and create a new user account through the signup page.

3.  **Stop the Application**: Return to your terminal and stop the running server (usually with `Ctrl+C`).

4.  **Grant Admin Privileges**: Run the `make_admin.py` script from your terminal, replacing `<username>` with the username of the account you just created.
    ```bash
    python make_admin.py <username>
    ```
    You should see a confirmation message that the user has been made an admin.

5.  **Restart the Application**:
     ```bash
    python app.py
    ```
6.  **Log In and Access Admin Portal**: Log in with the user's credentials. You can now access the admin portal by navigating to the `/admin` page.

### 6. Verify your setup

Use the health endpoint after starting the app:

```bash
curl http://localhost:5000/api/health
```

## User Authentication

The application now includes a secure user authentication system:

### Features
- **User Registration**: Create new accounts with email verification
- **Secure Login**: Password-protected access
- **User-Specific Data**: Each user has their own chat history and uploaded files
- **Session Management**: Automatic login persistence
- **Password Security**: Hashed passwords with Werkzeug

### User Management

#### Creating New Users
1. Navigate to `/signup` in your browser
2. Fill in username, email, and password
3. Password requirements:
   - At least 8 characters
   - At least one uppercase letter
   - At least one lowercase letter
   - At least one number

#### Logging In
1. Navigate to `/login` in your browser
2. Enter your username and password
3. You'll be redirected to the main chat interface

#### User Data Isolation
- Each user can only see their own chat history
- Uploaded files are user-specific
- No data sharing between users

#### Security Features
- Password hashing using Werkzeug
- Session-based authentication
- Automatic logout on session expiry
- Input validation and sanitization

## Usage

### Quick Start

#### Windows
```bash
# First time only: create tables
python init_db.py

# Using PowerShell (recommended)
.\start.ps1

# Or using batch file
start.bat
```

#### Linux/Mac
```bash
# Make sure Ollama is running
ollama serve

# Start the application
python app.py
```

### Manual Start

1. **Start Ollama**
   ```bash
   ollama serve
   ```

2. **Initialize the database (first time only)**
   ```bash
   python init_db.py
   ```

3. **Run the Web Application**
   ```bash
   python app.py
   ```

4. **Open in Browser**
   Navigate to `http://localhost:5000` in your web browser to start chatting!

## Configuration

Configure via environment files or variables. The app loads, in order:
- `.env` (if present)
- `config.env`
- `instance/config.env`

Edit `config.env` or `config.py` to customize the application:

```python
# Change the model
MODEL_NAME = "gemma2b"  # or "llama2", "mistral", etc.

# Adjust model parameters
DEFAULT_TEMPERATURE = 0.7
DEFAULT_TOP_P = 0.9
DEFAULT_TOP_K = 40

# File upload settings
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
SUPPORTED_FILE_TYPES = ['.txt', '.md', '.py', '.js', '.html', '.css', '.json', '.csv']

# Server settings
HOST = "0.0.0.0"
PORT = 5000
```

## Changing the Model

The application is designed to work with any model available in Ollama. Here's how to change the model:

### Step 1: Choose Your Model

First, decide which model you want to use. Some popular options include:

- **Gemma Models**: `gemma3:12b`, `gemma3:6b`, `gemma2:27b`, `gemma2:9b`
- **Llama Models**: `llama3.1:8b`, `llama3.1:70b`, `llama2:13b`, `llama2:7b`
- **Mistral Models**: `mistral:7b`, `mistral:large`, `mixtral:8x7b`
- **Code Models**: `codellama:7b`, `codellama:13b`, `codellama:34b`
- **Other Models**: `phi3:3.8b`, `qwen2.5:7b`, `neural-chat:7b`

### Step 2: Pull the Model

Download the model to your local Ollama installation:

```bash
# Example: Pull Gemma 3 12B
ollama pull gemma3:12b

# Example: Pull Llama 3.1 8B
ollama pull llama3.1:8b

# Example: Pull Mistral 7B
ollama pull mistral:7b

# Example: Pull Code Llama 7B
ollama pull codellama:7b
```

### Step 3: Update Configuration

Edit the `config.py` file and change the `MODEL_NAME` variable:

```python
# For Gemma 3 12B
MODEL_NAME = "gemma3:12b"

# For Llama 3.1 8B
MODEL_NAME = "llama3.1:8b"

# For Mistral 7B
MODEL_NAME = "mistral:7b"

# For Code Llama 7B
MODEL_NAME = "codellama:7b"
```

### Step 4: Adjust Model Parameters (Optional)

Different models may work better with different parameters. You can adjust these in `config.py`:

```python
# More creative responses (higher temperature)
DEFAULT_TEMPERATURE = 0.8

# More focused responses (lower temperature)
DEFAULT_TEMPERATURE = 0.3

# Adjust top-p for response diversity
DEFAULT_TOP_P = 0.9

# Adjust top-k for response variety
DEFAULT_TOP_K = 40
```

### Step 5: Restart the Application

After changing the configuration, restart the application:

```bash
# Stop the current application (Ctrl+C)
# Then restart
python app.py
```

### Step 6: Verify the Change

1. Check the model status in the web interface
2. Look for the model name in the status bar
3. Test with a simple message to ensure it's working

### Model-Specific Considerations

#### Memory Requirements
- **Small models (7B)**: ~4-8GB RAM
- **Medium models (13B)**: ~8-16GB RAM  
- **Large models (70B)**: ~32GB+ RAM

#### Performance Tips
- Use smaller models for faster responses
- Use larger models for better quality
- Consider your hardware capabilities

#### Model Capabilities
- **Code-focused models** (Code Llama): Better for programming tasks
- **General models** (Llama, Gemma): Good for general conversation
- **Specialized models**: May excel in specific domains

### Troubleshooting Model Changes

#### Model Not Found Error
```bash
# Check available models
ollama list

# Pull the model if not available
ollama pull <model-name>
```

#### Out of Memory Error
- Try a smaller model
- Close other applications
- Check your system's available RAM

#### Slow Responses
- Consider using a smaller model
- Check if Ollama is using GPU acceleration
- Monitor system resources

#### Model Not Responding
```bash
# Restart Ollama
ollama serve

# Check model status
ollama list
```

### Example: Switching to Llama 3.1 8B

```bash
# 1. Pull the model
ollama pull llama3.1:8b

# 2. Edit config.py
# Change MODEL_NAME = "llama3.1:8b"

# 3. Restart the application
python app.py
```

### Example: Switching to Code Llama for Programming

```bash
# 1. Pull Code Llama
ollama pull codellama:7b

# 2. Edit config.py
# Change MODEL_NAME = "codellama:7b"
# Optionally adjust temperature for more focused code generation
# DEFAULT_TEMPERATURE = 0.2

# 3. Restart the application
python app.py
```

## API Endpoints

- `GET /` - Main chat interface
- `POST /api/chat` - Send a message (non-streaming)
- `POST /api/chat/stream` - Send a message (streaming)
- `GET /api/chats` - Get all chat sessions
- `GET /api/chats/<chat_id>` - Get specific chat session
- `DELETE /api/chats/<chat_id>` - Delete a chat session
- `POST /api/upload` - Upload a file
- `GET /api/models` - Get available Ollama models
- `GET /api/health` - Health check endpoint

## File Upload Support

The application supports uploading and analyzing the following file types:

- **Text files**: `.txt`, `.md`
- **Code files**: `.py`, `.js`, `.html`, `.css`
- **Data files**: `.json`, `.csv`
- **Config files**: `.xml`, `.yaml`, `.yml`, `.toml`, `.ini`, `.cfg`, `.conf`

When you upload a file, its content will be included in the context sent to the AI model, allowing you to ask questions about the file content.

## Troubleshooting

### Test Your Setup

Run the test script to diagnose issues:

```bash
python test_setup.py
```

### Model Not Found

If you get an error about the model not being found, make sure you've pulled the correct model:

```bash
ollama list
```

If `gemma3:12b` is not listed, pull it:

```bash
ollama pull gemma3:12b
```

### Connection Errors

If you see "Disconnected" status:

1. Make sure Ollama is running: `ollama serve`
2. Check if Ollama is accessible at `http://localhost:11434`
3. Verify the model is available: `ollama list`

### File Upload Issues

- Ensure the `uploads` directory has write permissions
- Check file size (large files may take time to process)
- Verify the file format is supported

### Common Issues

1. **"Module not found" errors**: Run `pip install -r requirements.txt`
2. **"Connection refused"**: Make sure Ollama is running with `ollama serve`
3. **"Model not found"**: Pull the model with `ollama pull gemma3:12b`

## Development

### Project Structure

```
LOCAL LLM/
├── app.py               # Main Flask application
├── config.py            # Configuration settings (reads env files)
├── config.env           # Env overrides (put DATABASE_URL here)
├── requirements.txt     # Python dependencies
├── start.ps1            # PowerShell startup script
├── start.bat            # Windows batch startup script
├── templates/           # HTML templates
├── static/              # CSS and assets
├── instance/            # Instance-specific files (not versioned)
│   └── config.env       # Optional per-instance overrides
├── uploads/             # Uploaded files (created automatically)
└── README.md            # This file
```

### Note on Auto-Created Folders and Files

> **The `uploads/` and `instance/` folders, as well as the database file (e.g., `local_llm_chat.db`), are automatically created by the application as needed. These folders and files are excluded from version control via `.gitignore` to protect your privacy and keep the repository clean. You do not need to create them manually—just follow the setup steps and they will be generated when you run the app for the first time.**

### Security Best Practice

> **Important:**  
> For production deployments, do not hardcode sensitive information (such as `SECRET_KEY` or database passwords) in `config.py`. Instead, use environment variables or a `.env` file to manage secrets securely. See the Flask documentation on [configuration best practices](https://flask.palletsprojects.com/en/latest/config/#instance-folders) for more details.

### Adding New Models

To use a different model:

1. Pull the model in Ollama: `ollama pull <model-name>`
2. Update the `MODEL_NAME` variable in `config.py`
3. Restart the application

### Customizing the Interface

The main interface is in `templates/index.html`. You can modify the CSS styles and JavaScript functionality to customize the appearance and behavior.

### Running Tests

```bash
python test_setup.py
```

This will check:
- Application file structure
- Configuration validity
- Python dependencies
- Ollama connection and model availability

## License

This project is open source and available under the MIT License.

## Contributing

Feel free to submit issues and enhancement requests!

## Database Management

### Database Options

Supported options:

1. **Neon PostgreSQL** (Recommended)
   - Managed Postgres, no local install
   - Requires SSL: add `?sslmode=require` to the URL
   - Set `DATABASE_URL` in `config.env`

2. **SQLite** (Development)
   - No installation required
   - Single file database: `local_llm_chat.db`

### Database Schema

The application uses three main tables:

- **`chats`**: Chat sessions with metadata
- **`messages`**: Individual messages in conversations
- **`uploaded_files`**: File uploads and their content

### Database Operations

```bash
# Initialize or migrate tables (uses DATABASE_URL)
python init_db.py

# Reset SQLite (development only)
del local_llm_chat.db  # Windows
rm local_llm_chat.db   # Linux/Mac
python init_db.py
```

### Migration from JSON

If you have existing chat data in JSON format, use `init_db.py` to initialize tables, then optionally migrate data using the helper in that script.

## OCR Support (Tesseract Installation)

To enable image text extraction (OCR), you must install Tesseract OCR on your system.

### Windows Installation

1. Download the official Tesseract installer for Windows:
   - [Tesseract 5.5.0 Windows Installer (64-bit)](https://github.com/tesseract-ocr/tesseract/releases/download/5.5.0/tesseract-ocr-w64-setup-5.5.0.20241111.exe)
2. Run the installer and follow the prompts. Note the install path (e.g., `C:\Program Files\Tesseract-OCR`).
3. Add the install path to your system `PATH` environment variable:
   - Open **System Properties** > **Environment Variables**
   - Edit the `Path` variable and add: `C:\Program Files\Tesseract-OCR`
4. Open a new terminal and verify installation:
   ```
   tesseract --version
   ```
   You should see version info. If you do, Tesseract is installed and ready to use.

If you see errors like `tesseract is not installed or it's not in your PATH`, follow the above steps.