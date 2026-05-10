# pdf_server.py
# This server extracts text from PDF bank statements

from flask import Flask, request, jsonify
from flask_cors import CORS
import fitz  # PyMuPDF
import base64
import io
import os

app = Flask(__name__)
CORS(app)  # Allow requests from N8N

@app.route('/health', methods=['GET'])
def health():
    """Check if server is running"""
    return jsonify({"status": "running", "message": "PDF server is alive!"})

@app.route('/extract', methods=['POST'])
def extract_text():
    """Extract text from base64 encoded PDF"""
    try:
        # Get data from request
        data = request.get_json()
        
        if not data or 'pdf_base64' not in data:
            return jsonify({
                "error": "No pdf_base64 field found in request"
            }), 400
        
        # Decode base64 PDF
        pdf_base64 = data['pdf_base64']
        
        # Remove data URI prefix if present
        if ',' in pdf_base64:
            pdf_base64 = pdf_base64.split(',')[1]
        
        pdf_bytes = base64.b64decode(pdf_base64)
        
        # Open PDF with PyMuPDF
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        
        full_text = ""
        page_count = len(doc)
        
        # Extract text from each page
        for page_num in range(page_count):
            page = doc[page_num]
            
            # Extract plain text
            page_text = page.get_text("text")
            full_text += f"\n--- Page {page_num + 1} ---\n"
            full_text += page_text
        
        doc.close()
        
        # Clean up text
        full_text = full_text.strip()
        
        if not full_text:
            return jsonify({
                "error": "No text found in PDF. It might be a scanned image PDF.",
                "suggestion": "Please use a digital bank statement, not a scanned copy"
            }), 422
        
        return jsonify({
            "success": True,
            "text": full_text,
            "pages": page_count,
            "characters": len(full_text)
        })
        
    except base64.binascii.Error:
        return jsonify({"error": "Invalid base64 encoding"}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/extract-url', methods=['POST'])
def extract_from_url():
    """Extract text from PDF URL (for Telegram file downloads)"""
    try:
        import urllib.request
        
        data = request.get_json()
        pdf_url = data.get('url')
        headers = data.get('headers', {})
        
        if not pdf_url:
            return jsonify({"error": "No URL provided"}), 400
        
        # Download PDF from URL
        req = urllib.request.Request(pdf_url, headers=headers)
        with urllib.request.urlopen(req) as response:
            pdf_bytes = response.read()
        
        # Extract text
        doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        full_text = ""
        
        for page_num in range(len(doc)):
            page = doc[page_num]
            full_text += page.get_text("text")
        
        doc.close()
        
        return jsonify({
            "success": True,
            "text": full_text.strip(),
            "pages": len(doc)
        })
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5001))
    print(f"🚀 PDF Extraction Server starting on port {port}")
    print(f"📄 Health check: http://localhost:{port}/health")
    print(f"📊 Extract endpoint: http://localhost:{port}/extract")
    app.run(host='0.0.0.0', port=port, debug=False)
