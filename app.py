"""
Voice-Based Calculator - Web Application
Flask backend with SQLite database
"""

from flask import Flask, render_template, request, jsonify
import sqlite3
import re
from datetime import datetime

app = Flask(__name__)

# ============================================
# DATABASE FUNCTIONS
# ============================================

def init_database():
    """Create SQLite database and table"""
    conn = sqlite3.connect('calculator_history.db')
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS calculations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            expression TEXT NOT NULL,
            result TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    conn.commit()
    conn.close()
    print("Database initialized!")

def save_calculation(expression, result):
    """Save calculation to database"""
    conn = sqlite3.connect('calculator_history.db')
    cursor = conn.cursor()
    cursor.execute(
        'INSERT INTO calculations (expression, result) VALUES (?, ?)',
        (expression, str(result))
    )
    conn.commit()
    conn.close()

def get_history(limit=20):
    """Get calculation history from database"""
    conn = sqlite3.connect('calculator_history.db')
    cursor = conn.cursor()
    cursor.execute(
        'SELECT id, expression, result, timestamp FROM calculations ORDER BY id DESC LIMIT ?',
        (limit,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    # Convert to list of dictionaries
    history = []
    for row in rows:
        history.append({
            'id': row[0],
            'expression': row[1],
            'result': row[2],
            'timestamp': row[3]
        })
    return history

def clear_history():
    """Clear all calculation history"""
    conn = sqlite3.connect('calculator_history.db')
    cursor = conn.cursor()
    cursor.execute('DELETE FROM calculations')
    conn.commit()
    conn.close()

# ============================================
# VOICE PARSING FUNCTIONS
# ============================================

def parse_voice_input(text):
    """Convert voice text to mathematical expression"""
    text = text.lower().strip()
    original = text
    
    # Number words to digits mapping
    word_to_num = {
        'zero': '0', 'one': '1', 'two': '2', 'three': '3', 'four': '4',
        'five': '5', 'six': '6', 'seven': '7', 'eight': '8', 'nine': '9',
        'ten': '10', 'eleven': '11', 'twelve': '12', 'thirteen': '13',
        'fourteen': '14', 'fifteen': '15', 'sixteen': '16', 'seventeen': '17',
        'eighteen': '18', 'nineteen': '19', 'twenty': '20', 'thirty': '30',
        'forty': '40', 'fifty': '50', 'sixty': '60', 'seventy': '70',
        'eighty': '80', 'ninety': '90', 'hundred': '100', 'thousand': '1000'
    }
    
    # Operation words to symbols mapping
    operations = {
        'divided by': '/',
        'multiplied by': '*',
        'to the power of': '**',
        'raised to': '**',
        'square root of': 'sqrt',
        'plus': '+',
        'add': '+',
        'minus': '-',
        'subtract': '-',
        'times': '*',
        'multiply': '*',
        'divide': '/',
        'into': '*',
        'over': '/',
        'power': '**',
        'modulo': '%',
        'mod': '%',
        'x': '*',
        'and': '+'
    }
    
    # Replace operation words with symbols (longer phrases first)
    for word, symbol in sorted(operations.items(), key=lambda x: -len(x[0])):
        text = text.replace(word, f' {symbol} ')
    
    # Replace number words with digits
    for word, num in word_to_num.items():
        text = re.sub(rf'\b{word}\b', num, text)
    
    # Handle square root specially
    if 'sqrt' in text:
        match = re.search(r'sqrt\s*(\d+\.?\d*)', text)
        if match:
            num = float(match.group(1))
            result = round(num ** 0.5, 4)
            return original, f"√{int(num)}", result
    
    # Clean the expression - keep only numbers and operators
    text = re.sub(r'[^0-9+\-*/%.() ]', '', text)
    expression = ''.join(text.split())
    
    return original, expression, None

def calculate(expression):
    """Safely evaluate the mathematical expression"""
    try:
        # Security check - only allow safe characters
        if not re.match(r'^[\d+\-*/%.() ]+$', expression):
            return None
        
        # Evaluate the expression
        result = eval(expression)
        
        # Round float results
        if isinstance(result, float):
            result = round(result, 4)
        
        return result
    except Exception as e:
        print(f"Calculation error: {e}")
        return None

# ============================================
# FLASK ROUTES
# ============================================

@app.route('/')
def index():
    """Serve the main HTML page"""
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def process_calculation():
    """Process voice input and return calculation result"""
    
    # Get the voice text from request
    data = request.json
    voice_text = data.get('text', '')
    
    if not voice_text:
        return jsonify({
            'success': False,
            'error': 'No input received'
        })
    
    # Parse the voice input
    original, expression, sqrt_result = parse_voice_input(voice_text)
    
    # Calculate result
    if sqrt_result is not None:
        result = sqrt_result
    else:
        result = calculate(expression)
    
    if result is not None:
        # Save to database
        save_calculation(original, result)
        
        # Create speech response
        speech = f"{original} equals {result}"
        
        return jsonify({
            'success': True,
            'expression': original,
            'math_expression': expression,
            'result': result,
            'speech': speech
        })
    else:
        return jsonify({
            'success': False,
            'error': 'Could not calculate. Try saying something like "5 plus 3"'
        })

@app.route('/history')
def history():
    """Return calculation history as JSON"""
    return jsonify(get_history())

@app.route('/clear-history', methods=['POST'])
def clear():
    """Clear all calculation history"""
    clear_history()
    return jsonify({'success': True})

# ============================================
# RUN THE APPLICATION
# ============================================

if __name__ == '__main__':
    # Initialize the database
    init_database()
    
    print("=" * 50)
    print("  VOICE CALCULATOR WEB APPLICATION")
    print("=" * 50)
    print("  Open your browser and go to:")
    print("  http://127.0.0.1:5000")
    print("=" * 50)
    
    # Run the Flask app
    app.run(debug=True)