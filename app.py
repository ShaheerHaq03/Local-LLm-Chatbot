from flask import Flask, request, jsonify, Response, stream_template, session, redirect, url_for, render_template, send_from_directory
from flask_cors import CORS
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
import requests
import json
import os
import uuid
from datetime import datetime
import werkzeug
from config import *
from models import db, Chat, Message, UploadedFile, User
from functools import wraps
import pytesseract
from PIL import Image
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

app = Flask(__name__)
CORS(app)

# Database configuration
app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your-secret-key-change-this-in-production'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True

# Initialize database and login manager
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    print(f"Loading user with id: {user_id}")
    user = User.query.filter_by(id=str(user_id)).first()
    print(f"Loaded user: {user}")
    return user

# Ensure upload folder exists
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def is_supported_file_type(filename):
    """Check if the file type is supported"""
    return any(filename.lower().endswith(ext) for ext in SUPPORTED_FILE_TYPES)

@app.route('/')
def startup():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    return render_template('startup.html')

@app.route('/chat')
@login_required
def index():
    from flask_login import current_user
    print(f"Chat access: authenticated={current_user.is_authenticated}, username={current_user.username}, is_admin={getattr(current_user, 'is_admin', None)}")
    return render_template('chat.html')

@app.route('/api/chat', methods=['POST'])
@login_required
def chat():
    data = request.json
    message = data.get('message', '')
    chat_id = data.get('chat_id')
    
    if not chat_id:
        chat_id = str(uuid.uuid4())
    
    # Find or create chat session
    chat_session = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first()
    
    if not chat_session:
        chat_session = Chat(
            id=chat_id,
            user_id=current_user.id,
            title=message[:50] + '...' if len(message) > 50 else message
        )
        db.session.add(chat_session)
    
    # Add user message
    user_message = Message(
        chat_id=chat_id,
        role='user',
        content=message
    )
    db.session.add(user_message)
    db.session.commit()
    
    # Prepare context from previous messages
    context = ""
    recent_messages = Message.query.filter_by(chat_id=chat_id).order_by(Message.timestamp.desc()).limit(MAX_CONTEXT_MESSAGES).all()
    recent_messages.reverse()  # Get chronological order
    
    for msg in recent_messages:
        if msg.role == 'user':
            context += f"User: {msg.content}\n"
        else:
            context += f"Assistant: {msg.content}\n"
    
    # Add latest OCR text if any image was uploaded in this chat
    latest_file = UploadedFile.query.filter_by(user_id=current_user.id).order_by(UploadedFile.uploaded_at.desc()).first()
    if latest_file and latest_file.ocr_text:
        context += f"\n[Extracted text from the most recent image uploaded in this chat:]\n{latest_file.ocr_text}\n"
    
    # Call Ollama API
    try:
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                "model": MODEL_NAME,
                "prompt": f"{context}User: {message}\nAssistant:",
                "stream": False,
                "temperature": DEFAULT_TEMPERATURE,
                "top_p": DEFAULT_TOP_P,
                "top_k": DEFAULT_TOP_K
            },
            timeout=30
        )
        
        if response.status_code == 200:
            result = response.json()
            assistant_message = Message(
                chat_id=chat_id,
                role='assistant',
                content=result.get('response', 'Sorry, I encountered an error.')
            )
            db.session.add(assistant_message)
            
            # Update chat title and timestamp
            chat_session.updated_at = datetime.utcnow()
            db.session.commit()
            
            return jsonify({
                'success': True,
                'chat_id': chat_id,
                'response': assistant_message.content,
                'message_id': assistant_message.id
            })
        else:
            return jsonify({
                'success': False,
                'error': f'Ollama API error: {response.status_code}'
            }), 500
            
    except requests.exceptions.RequestException as e:
        return jsonify({
            'success': False,
            'error': f'Connection error: {str(e)}'
        }), 500

@app.route('/api/chat/stream', methods=['POST'])
@login_required
def chat_stream():
    data = request.json
    message = data.get('message', '')
    chat_id = data.get('chat_id')
    user = current_user._get_current_object()

    if not chat_id:
        chat_id = str(uuid.uuid4())

    def generate():
        # Ensure we're in the Flask application context
        with app.app_context():
            # Find or create chat session
            chat_session = Chat.query.filter_by(id=chat_id, user_id=user.id).first()

            if not chat_session:
                chat_session = Chat(
                    id=chat_id,
                    user_id=user.id,
                    title=message[:50] + '...' if len(message) > 50 else message
                )
                db.session.add(chat_session)
            
            # Add user message
            user_message = Message(
                chat_id=chat_id,
                role='user',
                content=message
            )
            db.session.add(user_message)
            db.session.commit()
            
            # Prepare context from previous messages
            context = ""
            recent_messages = Message.query.filter_by(chat_id=chat_id).order_by(Message.timestamp.desc()).limit(MAX_CONTEXT_MESSAGES).all()
            recent_messages.reverse()  # Get chronological order
            
            for msg in recent_messages:
                if msg.role == 'user':
                    context += f"User: {msg.content}\n"
                else:
                    context += f"Assistant: {msg.content}\n"
            
            # Add latest OCR text if any image was uploaded in this chat
            latest_file = UploadedFile.query.filter_by(user_id=user.id).order_by(UploadedFile.uploaded_at.desc()).first()
            if latest_file and latest_file.ocr_text:
                context += f"\n[Extracted text from the most recent image uploaded in this chat:]\n{latest_file.ocr_text}\n"
            
            # Stream from Ollama API
            try:
                response = requests.post(
                    f"{OLLAMA_BASE_URL}/api/generate",
                    json={
                        "model": MODEL_NAME,
                        "prompt": f"{context}User: {message}\nAssistant:",
                        "stream": True,
                        "temperature": DEFAULT_TEMPERATURE,
                        "top_p": DEFAULT_TOP_P,
                        "top_k": DEFAULT_TOP_K
                    },
                    stream=True,
                    timeout=30
                )
                
                response.raise_for_status()
                
                full_response = ""
                
                for line in response.iter_lines():
                    if line:
                        try:
                            data = json.loads(line.decode('utf-8'))
                            if 'response' in data:
                                chunk = data['response']
                                full_response += chunk
                                yield f"data: {json.dumps({'chunk': chunk, 'done': False})}\n\n"
                            
                            if data.get('done', False):
                                with app.app_context():
                                    # Save the complete response
                                    assistant_message = Message(
                                        chat_id=chat_id,
                                        role='assistant',
                                        content=full_response
                                    )
                                    db.session.add(assistant_message)
                                    
                                    # Update chat title and timestamp
                                    chat_session = db.session.get(Chat, chat_id)
                                    if chat_session:
                                        chat_session.updated_at = datetime.utcnow()
                                    db.session.commit()
                                
                                yield f"data: {json.dumps({'chunk': '', 'done': True, 'chat_id': chat_id})}\n\n"
                                break
                                
                        except json.JSONDecodeError:
                            continue
                            
            except requests.exceptions.RequestException as e:
                yield f"data: {json.dumps({'error': f'Connection error: {str(e)}'})}\n\n"
    
    return Response(generate(), mimetype='text/plain')

@app.route('/api/chat/regenerate', methods=['POST'])
@login_required
def regenerate_stream():
    data = request.json
    message_id = data.get('message_id')
    new_content = data.get('new_content')
    user = current_user._get_current_object()

    if not message_id or not new_content:
        return jsonify({'success': False, 'error': 'Message ID and new content are required.'}), 400

    def generate():
        with app.app_context():
            # 1. Find and update the target message
            target_message = db.session.get(Message, message_id)
            
            if not target_message:
                yield f"data: {json.dumps({'error': 'Message not found.'})}\n\n"
                return

            chat = db.session.get(Chat, target_message.chat_id)
            if not chat or chat.user_id != user.id:
                yield f"data: {json.dumps({'error': 'Access denied.'})}\n\n"
                return
            
            if target_message.role != 'user':
                yield f"data: {json.dumps({'error': 'Can only edit user messages.'})}\n\n"
                return

            target_message.content = new_content
            target_message.timestamp = datetime.utcnow()

            # 2. Delete all subsequent messages in the chat
            Message.query.filter(
                Message.chat_id == chat.id,
                Message.timestamp > target_message.timestamp
            ).delete(synchronize_session=False)

            db.session.commit()

            # 3. Now, generate a new response
            yield from _generate_and_stream_for_chat(chat.id, user.id)

    return Response(generate(), mimetype='text/event-stream')

def _generate_and_stream_for_chat(chat_id, user_id, user_message_id=None):
    """
    A generator function that takes a chat_id, prepares context,
    and streams a response from the Ollama API.
    It saves the assistant's final response to the database.
    """
    with app.app_context():
        chat_session = db.session.get(Chat, chat_id)
        if not chat_session or chat_session.user_id != user_id:
            yield f"data: {json.dumps({'error': 'Chat not found or access denied.'})}\n\n"
            return
            
        context = ""
        recent_messages = Message.query.filter_by(chat_id=chat_id).order_by(Message.timestamp.desc()).limit(MAX_CONTEXT_MESSAGES).all()
        recent_messages.reverse()
        
        for msg in recent_messages:
            context += f"{'User' if msg.role == 'user' else 'Assistant'}: {msg.content}\\n"
        
        final_prompt_to_ollama = context + "Assistant:"

        try:
            response = requests.post(
                f"{OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": MODEL_NAME,
                    "prompt": final_prompt_to_ollama,
                    "stream": True, "temperature": DEFAULT_TEMPERATURE, "top_p": DEFAULT_TOP_P, "top_k": DEFAULT_TOP_K
                },
                stream=True, timeout=30
            )
            response.raise_for_status()
            
            full_response = ""
            for line in response.iter_lines():
                if line:
                    try:
                        data = json.loads(line.decode('utf-8'))
                        if 'response' in data:
                            chunk = data['response']
                            full_response += chunk
                            yield f"data: {json.dumps({'chunk': chunk, 'done': False})}\n\n"
                        
                        if data.get('done', False):
                            assistant_message = Message(chat_id=chat_id, role='assistant', content=full_response)
                            db.session.add(assistant_message)
                            chat_session.updated_at = datetime.utcnow()
                            db.session.commit()
                            
                            payload = {'chunk': '', 'done': True, 'chat_id': chat_id}
                            if user_message_id:
                                payload['user_message_id'] = user_message_id

                            yield f"data: {json.dumps(payload)}\n\n"
                            break
                    except json.JSONDecodeError:
                        continue
                        
        except requests.exceptions.RequestException as e:
            yield f"data: {json.dumps({'error': f'Connection error: {str(e)}'})}\n\n"

@app.route('/api/chats', methods=['GET'])
@login_required
def get_chats():
    chats = Chat.query.filter_by(user_id=current_user.id).order_by(Chat.updated_at.desc()).all()
    return jsonify({
        'success': True,
        'chats': [chat.to_dict() for chat in chats]
    })

@app.route('/api/chats/<chat_id>', methods=['GET'])
@login_required
def get_chat(chat_id):
    chat = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first()
    if chat:
        return jsonify({
            'success': True,
            'chat': chat.to_dict()
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Chat not found'
        }), 404

@app.route('/api/chats/<chat_id>', methods=['DELETE'])
@login_required
def delete_chat(chat_id):
    chat = Chat.query.filter_by(id=chat_id, user_id=current_user.id).first()
    if chat:
        db.session.delete(chat)
        db.session.commit()
        return jsonify({
            'success': True,
            'message': 'Chat deleted successfully'
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Chat not found'
        }), 404

@app.route('/api/upload', methods=['POST'])
@login_required
def upload_file():
    if 'file' not in request.files:
        return jsonify({
            'success': False,
            'error': 'No file provided'
        }), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({
            'success': False,
            'error': 'No file selected'
        }), 400
    
    # Check file size
    file.seek(0, 2)  # Seek to end
    file_size = file.tell()
    file.seek(0)  # Reset to beginning
    
    if file_size > MAX_FILE_SIZE:
        return jsonify({
            'success': False,
            'error': f'File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB'
        }), 400
    
    # Check file type
    if not is_supported_file_type(file.filename):
        return jsonify({
            'success': False,
            'error': f'Unsupported file type. Supported types: {", ".join(SUPPORTED_FILE_TYPES)}'
        }), 400
    
    if file:
        # Secure filename
        filename = werkzeug.utils.secure_filename(file.filename)
        file_path = os.path.join(UPLOAD_FOLDER, filename)
        
        # Save file
        file.save(file_path)
        
        # Read file content for processing
        file_extension = os.path.splitext(filename)[1].lower()
        image_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
        extracted_text = None
        try:
            if file_extension in image_extensions:
                # For images, run OCR
                try:
                    image = Image.open(file_path)
                    extracted_text = pytesseract.image_to_string(image)
                    content = f"[Image file: {filename}]\nExtracted Text:\n{extracted_text.strip()}"
                except Exception as ocr_err:
                    extracted_text = None
                    content = f"[Image file: {filename}]\n(OCR failed)"
            elif file_extension in ['.pdf', '.doc', '.docx', '.xls', '.xlsx', '.ppt', '.pptx']:
                content = f"[Document file: {filename}]"
            else:
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        content = f.read()
                except UnicodeDecodeError:
                    try:
                        with open(file_path, 'r', encoding='latin-1') as f:
                            content = f.read()
                    except:
                        content = f"[Binary file: {filename}]"
        except Exception as e:
            content = f"[File upload error: {filename}]"
        
        # Save to database
        uploaded_file = UploadedFile(
            user_id=current_user.id,
            filename=filename,
            original_filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            content_type=file.content_type,
            content=content
        )
        # Save extracted text if available
        if extracted_text is not None:
            uploaded_file.ocr_text = extracted_text.strip()
        db.session.add(uploaded_file)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'filename': filename,
            'content': content,
            'size': len(content),
            'file_id': uploaded_file.id,
            'url': url_for('uploaded_file', filename=filename),
            'ocr_text': extracted_text.strip() if extracted_text else None
        })

@app.route('/uploads/<filename>')
@login_required
def uploaded_file(filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route('/api/models', methods=['GET'])
def get_models():
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags")
        if response.status_code == 200:
            models = response.json().get('models', [])
            return jsonify({
                'success': True,
                'models': models
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to fetch models'
            }), 500
    except requests.exceptions.RequestException as e:
        return jsonify({
            'success': False,
            'error': f'Connection error: {str(e)}'
        }), 500

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint to verify Ollama connection and database"""
    try:
        # Check Ollama connection
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        ollama_connected = response.status_code == 200
        
        # Check database connection
        try:
            chat_count = Chat.query.count()
            db_connected = True
        except Exception as e:
            db_connected = False
            db_error = str(e)
        
        if ollama_connected and db_connected:
            return jsonify({
                'success': True,
                'status': 'healthy',
                'ollama_connected': True,
                'database_connected': True,
                'chat_count': chat_count
            })
        else:
            return jsonify({
                'success': False,
                'status': 'unhealthy',
                'ollama_connected': ollama_connected,
                'database_connected': db_connected,
                'error': f'Ollama: {"OK" if ollama_connected else "Failed"}, Database: {"OK" if db_connected else db_error}'
            }), 500
            
    except requests.exceptions.RequestException as e:
        return jsonify({
            'success': False,
            'status': 'unhealthy',
            'ollama_connected': False,
            'database_connected': False,
            'error': f'Connection error: {str(e)}'
        }), 500

# Authentication routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        # If already logged in, redirect based on user type
        if current_user.username == 'admin':
            return redirect(url_for('admin_dashboard'))
        else:
            return redirect(url_for('index'))

    if request.method == 'POST':
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        remember = data.get('remember', False)

        # First, check for admin credentials
        if username == 'admin' and password == 'admin123':
            # Check if admin user exists in database, if not create it
            admin_user = User.query.filter_by(username='admin').first()
            if not admin_user:
                admin_user = User(username='admin', email='admin@local-llm.com', is_admin=True)
                admin_user.set_password('admin123')
                db.session.add(admin_user)
                db.session.commit()
            
            # Update last login
            admin_user.last_login = datetime.utcnow()
            db.session.commit()
            
            login_user(admin_user, remember=remember)
            print(f"Admin logged in: {admin_user.username}")
            return jsonify({'success': True, 'is_admin': True, 'redirect': '/admin'})

        # Check for regular user in database
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            # Update last login
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            login_user(user, remember=remember)
            print(f"Regular user logged in: {user.username}")
            return jsonify({'success': True, 'is_admin': False, 'redirect': '/chat'})
        
        # User not found - prompt for signup
        return jsonify({'success': False, 'error': 'User not found. Please sign up.', 'redirect': '/signup'}), 404

    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'GET':
        return render_template('signup.html')
    
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    
    if not username or not email or not password:
        return jsonify({'success': False, 'error': 'Username, email, and password are required'}), 400
    
    # Check if user already exists
    if User.query.filter_by(username=username).first():
        return jsonify({'success': False, 'error': 'Username already exists'}), 400
    
    if User.query.filter_by(email=email).first():
        return jsonify({'success': False, 'error': 'Email already exists'}), 400
    
    # Create new user (regular user, not admin)
    user = User(username=username, email=email, is_admin=False)
    user.set_password(password)
    
    try:
        db.session.add(user)
        db.session.commit()
        login_user(user)
        print(f"New user signed up: {user.username}")
        return jsonify({'success': True, 'user': user.to_dict(), 'redirect': '/chat'})
    except Exception as e:
        db.session.rollback()
        print(f"Error creating user: {e}")
        return jsonify({'success': False, 'error': 'Error creating user'}), 500

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        print(f"Admin check: authenticated={current_user.is_authenticated}, is_admin={current_user.is_admin}")
        if not current_user.is_authenticated or not current_user.is_admin:
            return redirect(url_for('login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('startup'))

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    users = User.query.all()
    return render_template('admin.html', users=users)

@app.route('/api/user')
@login_required
def get_current_user():
    return jsonify({'success': True, 'user': current_user.to_dict()})

@app.route('/api/check-auth')
def check_auth():
    if current_user.is_authenticated:
        return jsonify({'success': True, 'authenticated': True, 'user': current_user.to_dict()})
    else:
        return jsonify({'success': True, 'authenticated': False})

@app.route('/session-debug')
def session_debug():
    from flask import session
    return str(session)

@app.route('/protected')
@login_required
def protected():
    from flask_login import current_user
    return f'Hello, {current_user.username}!'

@app.route('/api/ocr', methods=['POST'])
@login_required
def ocr_image():
    if 'file' not in request.files:
        return jsonify({'success': False, 'error': 'No file provided'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No file selected'}), 400
    try:
        image = Image.open(file.stream)
        text = pytesseract.image_to_string(image)
        return jsonify({'success': True, 'text': text.strip()})
    except Exception as e:
        return jsonify({'success': False, 'error': f'OCR failed: {str(e)}'}), 500

if __name__ == '__main__':
    print(f"Starting Local LLM Chat Application...")
    print(f"Model: {MODEL_NAME}")
    print(f"Ollama URL: {OLLAMA_BASE_URL}")
    print(f"Database: {DATABASE_URL}")
    print(f"Server: http://{HOST}:{PORT}")
    print(f"Press Ctrl+C to stop")
    print("-" * 50)
    
    app.run(debug=DEBUG, host=HOST, port=PORT) 