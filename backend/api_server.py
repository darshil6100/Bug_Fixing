# app.py (updated)
from flask import Flask, request, jsonify, Response, g
from flask_cors import CORS
import json
import sys
import os
from datetime import datetime
import threading
from queue import Queue
from functools import wraps

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from integrated_test_and_fix import IntegratedTestAndFix
from test_frontend import TestCase
from auth_service import auth_service

app = Flask(__name__)
CORS(app, supports_credentials=True)

log_queue = Queue()

# Add JWT secret to app config
app.config['JWT_SECRET'] = os.getenv('JWT_SECRET', 'your-super-secret-jwt-key-change-this')
app.config['SECRET_KEY'] = os.getenv('FLASK_SECRET_KEY', 'another-secret-key-for-flask')

class LogCapture:
    def __init__(self, queue):
        self.queue = queue
        self.terminal = sys.stdout

    def write(self, message):
        self.terminal.write(message)
        if message.strip():
            self.queue.put({
                'type': 'log',
                'message': message.strip(),
                'level': 'info',
                'timestamp': datetime.now().isoformat()
            })

    def flush(self):
        self.terminal.flush()

def generate_logs():
    while True:
        log = log_queue.get()
        if log is None:
            break
        yield f"data: {json.dumps(log)}\n\n"

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        user, error = auth_service.validate_token_from_request()
        if error:
            return jsonify({'error': error}), 401
        g.user = user
        return f(*args, **kwargs)
    return decorated_function

# Authentication routes
@app.route('/api/auth/signup', methods=['POST'])
def signup():
    try:
        data = request.json
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        
        user, error = auth_service.sign_up(email, password)
        if error:
            return jsonify({'error': error}), 400
        
        return jsonify({
            'user': {
                'id': user['id'],
                'email': user['email'],
                'created_at': user['created_at'].isoformat() if user['created_at'] else None
            },
            'message': 'User created successfully'
        }), 201
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/signin', methods=['POST'])
def signin():
    try:
        data = request.json
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({'error': 'Email and password are required'}), 400
        
        user_info, error = auth_service.sign_in(email, password)
        if error:
            return jsonify({'error': error}), 401
        
        response = jsonify({
            'user': {
                'id': user_info['id'],
                'email': user_info['email']
            },
            'token': user_info['token']
        })
        
        # Set secure cookie (optional)
        response.set_cookie(
            'auth_token',
            user_info['token'],
            httponly=True,
            secure=app.config.get('ENV') == 'production',
            samesite='Strict',
            max_age=604800  # 7 days
        )
        
        return response
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/signout', methods=['POST'])
@login_required
def signout():
    try:
        token = request.headers.get('Authorization', '').split(' ')[1]
        success, error = auth_service.sign_out(token)
        
        if not success:
            return jsonify({'error': error}), 500
        
        response = jsonify({'message': 'Signed out successfully'})
        response.delete_cookie('auth_token')
        return response
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/me', methods=['GET'])
def get_current_user():
    try:
        user, error = auth_service.validate_token_from_request()
        if error:
            return jsonify({'error': error}), 401
        
        return jsonify({'user': user})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/auth/password', methods=['PUT'])
@login_required
def update_password():
    try:
        data = request.json
        current_password = data.get('current_password')
        new_password = data.get('new_password')
        
        if not current_password or not new_password:
            return jsonify({'error': 'Current and new password are required'}), 400
        
        success, error = auth_service.update_password(g.user['id'], current_password, new_password)
        if not success:
            return jsonify({'error': error}), 400
        
        return jsonify({'message': 'Password updated successfully'})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Protected test route
@app.route('/api/run-tests', methods=['POST'])
@login_required
def run_tests():
    try:
        user_id = g.user['id']
        data = request.json
        config = data.get('config', {})
        test_cases_data = data.get('test_cases', [])

        if not config.get('frontend_url') or not config.get('llm_api_key'):
            return jsonify({'error': 'Missing required configuration'}), 400

        if not test_cases_data:
            return jsonify({'error': 'No test cases provided'}), 400

        # DEBUG: Print what we received
        print("=== DEBUG: Received target files ===")
        print("Frontend target files:", config.get('frontend_target_files'))
        print("Backend target files:", config.get('backend_target_files'))
        print("Frontend target files type:", type(config.get('frontend_target_files')))
        print("Backend target files type:", type(config.get('backend_target_files')))

        # Process target files to ensure they are proper lists
        def process_target_files(target_files):
            if isinstance(target_files, str):
                # If it's a string, split by newlines and filter empty lines
                return [f.strip() for f in target_files.split('\n') if f.strip()]
            elif isinstance(target_files, list):
                return target_files
            else:
                return []

        frontend_target_files = process_target_files(config.get('frontend_target_files', []))
        backend_target_files = process_target_files(config.get('backend_target_files', []))

        print("=== DEBUG: Processed target files ===")
        print("Processed frontend_target_files:", frontend_target_files)
        print("Processed backend_target_files:", backend_target_files)

        test_cases = [
            TestCase(
                name=tc['name'],
                description=tc['description'],
                steps=tc['steps'],
                expected_outcome=tc['expected_outcome']
            )
            for tc in test_cases_data
        ]

        def run_tests_async():
            log_capture = LogCapture(log_queue)
            sys.stdout = log_capture
            sys.stderr = log_capture

            try:
                integrated_system = IntegratedTestAndFix(
                    frontend_url=config['frontend_url'],
                    frontend_path=config.get('frontend_path', ''),
                    backend_path=config.get('backend_path', ''),
                    llm_api_key=config['llm_api_key'],
                    programming_language_frontend=config.get('programming_language_frontend', 'angular + ionic'),
                    programming_language_backend=config.get('programming_language_backend', 'python'),
                    backend_target_files=backend_target_files,
                    frontend_target_files=frontend_target_files
                )

                # Log test start with user info
                log_queue.put({
                    'type': 'log',
                    'message': f'User {user_id} started test execution',
                    'level': 'info'
                })

                for idx, test_case in enumerate(test_cases, 1):
                    log_queue.put({
                        'type': 'progress',
                        'current': idx,
                        'total': len(test_cases)
                    })

                    integrated_system.run_frontend_tests_and_fix(
                        backend_target_files=backend_target_files,
                        frontend_target_files=frontend_target_files,
                        test_steps=test_case.steps,
                        test_cases=[test_case]
                    )

                log_queue.put({
                    'type': 'complete',
                    'success': True,
                    'message': f'Successfully completed {len(test_cases)} test case(s)'
                })

            except Exception as e:
                log_queue.put({
                    'type': 'log',
                    'message': f'Error during test execution: {str(e)}',
                    'level': 'error'
                })
                log_queue.put({
                    'type': 'complete',
                    'success': False,
                    'message': str(e)
                })
            finally:
                sys.stdout = log_capture.terminal
                sys.stderr = log_capture.terminal
                log_queue.put(None)

        thread = threading.Thread(target=run_tests_async)
        thread.start()

        return Response(generate_logs(), mimetype='text/event-stream')

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    return jsonify({
        'status': 'healthy', 
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'authenticated': False
    })

@app.route('/protected-health', methods=['GET'])
@login_required
def protected_health():
    return jsonify({
        'status': 'healthy', 
        'timestamp': datetime.now().isoformat(),
        'version': '1.0.0',
        'authenticated': True,
        'user': g.user['email']
    })

if __name__ == '__main__':
    # Load environment variables
    from dotenv import load_dotenv
    load_dotenv()
    
    # Ensure required environment variables are set
    required_vars = ['JWT_SECRET', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"Warning: Missing environment variables: {missing_vars}")
    
    app.run(host='0.0.0.0', port=8001, debug=True, threaded=True)