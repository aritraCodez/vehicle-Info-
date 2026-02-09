import requests
from bs4 import BeautifulSoup
import re
from PIL import Image
from io import BytesIO
import logging
import urllib3
from flask import Flask, render_template, request, jsonify
import json

# Suppress SSL warnings (for self-signed certificates)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)

# Function to fetch vehicle details
def fetch_vehicle_details(license_plate):
    url = f"https://www.carinfo.app/rc-details/{license_plate}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, allow_redirects=True, verify=False)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to retrieve data for {license_plate}: {e}")
        return None
    
    soup = BeautifulSoup(response.text, 'html.parser')
    page_text = soup.get_text(separator='\n').strip()
    
    patterns = {
        'Owner Name': r'Owner Name\s*([\w\s*]+)',
        'Maker': r'Maker\s*([\s\S]*?)(?=\n[A-Za-z])',
        'RTO Number': r'Number\s*([\w-]+)',
        'Registered RTO Address': r'Registered RTO\s*([\s\S]*?)(?=\n[A-Za-z])',
        'City': r'City\s*([\w\s]+)',
        'State': r'State\s*([\w\s]+)',
        'RTO Phone Number': r'RTO Phone number\s*([\+\d-]+)',
        'Email': r'Email\s*([\w@.]+)',
    }
    
    results = {}
    for key, pattern in patterns.items():
        matches = re.findall(pattern, page_text)
        if matches:
            combined = ' '.join(set(match.strip() for match in matches))
            results[key] = combined
        else:
            results[key] = 'Not found'
            logger.warning(f"No data found for {key}")
    
    if results['Maker'] and results['Maker'] != 'Not found':
        maker_parts = re.split(r'\s*\n\s*', results['Maker'])
        results['Maker'] = ' '.join(part.strip() for part in maker_parts if part.strip())
    
    if results['Owner Name'] and results['Owner Name'] != 'Not found':
        owner_parts = re.split(r'\s*\n\s*', results['Owner Name'])
        results['Owner Name'] = ' '.join(part.strip() for part in owner_parts if part.strip())
    
    logger.info("Vehicle Details:")
    for key, value in results.items():
        logger.info(f"{key}: {value}")
    
    return results

# Function to fetch vehicle image
def fetch_vehicle_image(license_plate):
    url = f"https://www.carinfo.app/rc-details/{license_plate}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    try:
        response = requests.get(url, headers=headers, allow_redirects=True, verify=False)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to retrieve data for {license_plate}: {e}")
        return None
    
    img_pattern = r'https://imgd\.aeplcdn\.com[\S]+'
    img_urls = re.findall(img_pattern, response.text)
    
    if img_urls:
        img_url = img_urls[0]
        try:
            img_response = requests.get(img_url, headers=headers, allow_redirects=True, verify=False)
            img_response.raise_for_status()
            
            logger.info(f"Image successfully retrieved for {license_plate}")
            return Image.open(BytesIO(img_response.content))
        except requests.exceptions.RequestException as e:
            logger.error(f"Failed to retrieve image from {img_url}: {e}")
    else:
        logger.warning("No image found with the specified URL pattern.")
    
    return None

@app.route('/', methods=['GET'])
def index():
    return render_template('index.html')

@app.route('/get_details', methods=['POST'])
def get_details():
    license_plate = request.form.get('license_plate')
    if not license_plate:
        return jsonify({'error': 'License plate number is required'})
    
    try:
        details = fetch_vehicle_details(license_plate)
        if details:
            return jsonify({'success': True, 'data': details})
        else:
            return jsonify({'success': False, 'error': 'No details found'})
    except Exception as e:
        logger.error(f"Error processing request: {e}")
        return jsonify({'success': False, 'error': str(e)})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
