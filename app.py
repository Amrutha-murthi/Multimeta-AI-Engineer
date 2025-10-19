from flask import Flask, render_template, request, jsonify, send_file
import os
import cv2
import numpy as np
from werkzeug.utils import secure_filename
import logging
import traceback

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-here'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Simple damage detector for testing
class SimpleDamageDetector:
    def detect_damage(self, image_path):
        """Simple damage detection for testing"""
        try:
            # Read image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError("Could not read image file")
            
            # Create a simple processed image with a mock bounding box
            processed_image = image.copy()
            height, width = image.shape[:2]
            
            # Draw a mock damage bounding box
            cv2.rectangle(processed_image, (50, 50), (200, 150), (0, 0, 255), 3)
            cv2.putText(processed_image, 'Mock Damage', (50, 40), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
            
            # Save processed image
            filename = os.path.basename(image_path)
            name, ext = os.path.splitext(filename)
            processed_filename = f"{name}_processed{ext}"
            processed_path = os.path.join('static', 'uploads', processed_filename)
            cv2.imwrite(processed_path, processed_image)
            
            return {
                'damage_detected': True,
                'damage_regions': [{'bbox': (50, 50, 150, 100), 'area': 15000}],
                'total_damage_area': 15000,
                'severity': 'moderate',
                'severity_multiplier': 0.7,
                'processed_image_path': f"uploads/{processed_filename}"
            }
        except Exception as e:
            logger.error(f"Error in mock damage detection: {str(e)}")
            raise

# Simple price analyzer for testing
class SimplePriceAnalyzer:
    def calculate_valuation(self, car_data, severity):
        """Simple valuation for testing"""
        multipliers = {'none': 1.0, 'minor': 0.9, 'moderate': 0.7, 'severe': 0.5}
        multiplier = multipliers.get(severity, 0.7)
        
        # Mock market data
        base_price = 750000
        adjusted_price = base_price * multiplier
        
        return {
            'market_average': base_price,
            'market_median': base_price,
            'price_range': {'min': base_price * 0.8, 'max': base_price * 1.2},
            'damage_severity': severity,
            'damage_multiplier': multiplier,
            'adjusted_value': adjusted_price,
            'similar_cars': [
                {
                    'title': f"{car_data['year']} {car_data['make']} {car_data['model']} Good Condition",
                    'price': base_price * 0.95,
                    'condition': 'Good',
                    'mileage': car_data['mileage'],
                    'location': 'Metro City',
                    'source': 'OLX'
                },
                {
                    'title': f"{car_data['year']} {car_data['make']} {car_data['model']} Well Maintained",
                    'price': base_price * 0.85,
                    'condition': 'Good',
                    'mileage': int(car_data['mileage']) + 5000,
                    'location': 'Major City',
                    'source': 'Cars24'
                }
            ],
            'total_listings_analyzed': 2
        }

# Initialize simple components for testing
damage_detector = SimpleDamageDetector()
price_analyzer = SimplePriceAnalyzer()

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

@app.route('/')
def index():
    logger.info("Home page accessed")
    return render_template('index.html')

@app.route('/detect-damage', methods=['POST'])
def detect_damage():
    try:
        logger.info("Damage detection request received")
        
        # Validate input
        if 'car_image' not in request.files:
            logger.error("No image file in request")
            return render_template('error.html', error="No image file provided")
        
        file = request.files['car_image']
        if file.filename == '':
            logger.error("No image selected")
            return render_template('error.html', error="No image selected")
        
        if not allowed_file(file.filename):
            logger.error(f"Invalid file type: {file.filename}")
            return render_template('error.html', error="Invalid file type. Please upload JPG, PNG, or GIF.")
        
        # Get car details
        make = request.form.get('make', '').strip()
        model = request.form.get('model', '').strip()
        year = request.form.get('year', '').strip()
        mileage = request.form.get('mileage', '').strip()

        logger.info(f"Car details: {make} {model} {year} {mileage}")

        if not all([make, model, year, mileage]):
            logger.error("Missing car details")
            return render_template('error.html', error="All car details are required")

        # Save uploaded file
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        logger.info(f"File saved: {filepath}")

        # Process image for damage detection
        logger.info("Starting damage detection")
        damage_result = damage_detector.detect_damage(filepath)
        logger.info(f"Damage detection completed: {damage_result['severity']}")

        # Calculate valuation
        car_data = {
            'make': make,
            'model': model,
            'year': year,
            'mileage': mileage
        }
        
        valuation_result = price_analyzer.calculate_valuation(car_data, damage_result['severity'])
        logger.info(f"Valuation calculated: {valuation_result['adjusted_value']}")

        # Prepare result data
        result = {
            'original_image': f'uploads/{filename}',
            'processed_image': damage_result['processed_image_path'],
            'damage_regions': damage_result['damage_regions'],
            'severity': damage_result['severity'],
            'severity_multiplier': damage_result['severity_multiplier'],
            'car_details': car_data,
            'valuation': valuation_result
        }

        logger.info("Rendering results page")
        return render_template('result.html', result=result)

    except Exception as e:
        logger.error(f"Error in damage detection: {str(e)}")
        logger.error(traceback.format_exc())
        return render_template('error.html', error=f"Processing error: {str(e)}")

@app.route('/api/health')
def health_check():
    return jsonify({'status': 'healthy', 'message': 'Server is running'})

@app.route('/test-upload', methods=['GET', 'POST'])
def test_upload():
    """Simple test endpoint"""
    if request.method == 'POST':
        return jsonify({'message': 'File received', 'data': request.form.to_dict()})
    return '''
    <form method="post" enctype="multipart/form-data">
        <input type="file" name="car_image">
        <input type="text" name="make" placeholder="Make">
        <input type="text" name="model" placeholder="Model">
        <input type="number" name="year" placeholder="Year">
        <input type="number" name="mileage" placeholder="Mileage">
        <button type="submit">Test</button>
    </form>
    '''

if __name__ == '__main__':
    logger.info("Starting Flask application")
    app.run(debug=True, host='0.0.0.0', port=5000)