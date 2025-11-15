import json
import os
import threading
from flask import Flask, render_template_string, request, jsonify
from flask_socketio import SocketIO, emit
import logging

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Global variable to store scraped data
scraped_data = []

# HTML template for the dashboard
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Crunchbase Scraper Dashboard</title>
    <script src="https://code.jquery.com/jquery-3.6.0.min.js"></script>
    <script src="https://cdn.socket.io/4.0.0/socket.io.min.js"></script>
    <style>
        body {
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .header {
            background-color: #2c3e50;
            color: white;
            padding: 20px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .company-card {
            background-color: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .company-name {
            font-size: 24px;
            font-weight: bold;
            color: #2c3e50;
            margin-bottom: 10px;
        }
        .company-info {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 15px;
        }
        .info-item {
            background-color: #ecf0f1;
            padding: 10px;
            border-radius: 4px;
        }
        .info-label {
            font-weight: bold;
            color: #34495e;
        }
        .info-value {
            margin-top: 5px;
            color: #2c3e50;
        }
        .form-container {
            background-color: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        .form-group {
            margin-bottom: 15px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
        }
        input[type="text"] {
            width: 100%;
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            font-size: 14px;
        }
        button {
            background-color: #3498db;
            color: white;
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 16px;
        }
        button:hover {
            background-color: #2980b9;
        }
        button:disabled {
            background-color: #95a5a6;
            cursor: not-allowed;
        }
        .status {
            padding: 10px;
            margin-bottom: 20px;
            border-radius: 4px;
            display: none;
        }
        .status.success {
            background-color: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .status.error {
            background-color: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        .loading {
            text-align: center;
            padding: 20px;
            display: none;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 2s linear infinite;
            margin: 0 auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .no-data {
            text-align: center;
            padding: 40px;
            color: #6c757d;
        }
        #results-container {
            min-height: 200px;
        }
        .progress-container {
            background-color: white;
            border-radius: 8px;
            padding: 20px;
            margin-bottom: 20px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            display: none;
        }
        .progress-bar {
            width: 100%;
            height: 20px;
            background-color: #ecf0f1;
            border-radius: 10px;
            overflow: hidden;
            margin-bottom: 10px;
        }
        .progress-fill {
            height: 100%;
            background-color: #3498db;
            width: 0%;
            transition: width 0.3s ease;
        }
        .progress-text {
            text-align: center;
            font-weight: bold;
            color: #34495e;
        }
        .results-loading {
            text-align: center;
            padding: 40px;
            color: #6c757d;
            display: none;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>Crunchbase Scraper Dashboard</h1>
        <p>View scraped company data in real-time</p>
    </div>

    <div class="form-container">
        <h2>Scrape New Company</h2>
        <form id="scrape-form">
            <div class="form-group">
                <label for="company_name">Company Name:</label>
                <input type="text" id="company_name" name="company_name" placeholder="e.g., Uber, OpenAI, Tesla" required>
            </div>
            <button type="submit" id="scrape-btn">Scrape Company</button>
        </form>
    </div>

    <div id="status" class="status"></div>

    <div class="loading" id="loading">
        <div class="spinner"></div>
        <p>Scraping company data... This may take a few minutes.</p>
    </div>

    <div class="progress-container" id="progress-container">
        <h3>Scraping Progress</h3>
        <div class="progress-bar">
            <div class="progress-fill" id="progress-fill"></div>
        </div>
        <div class="progress-text" id="progress-text">Initializing...</div>
    </div>

    <div id="results-container">
        {% if companies %}
            {% for company in companies %}
            <div class="company-card">
                <div class="company-name">{{ company.company_name }}</div>
                <div class="company-info">
                    {% if company.location != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Location</div>
                        <div class="info-value">{{ company.location }}</div>
                    </div>
                    {% endif %}
                    {% if company.description != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Description</div>
                        <div class="info-value">{{ company.description }}</div>
                    </div>
                    {% endif %}
                    {% if company.funding_details != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Funding Details</div>
                        <div class="info-value">{{ company.funding_details }}</div>
                    </div>
                    {% endif %}
                    {% if company.investors != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Investors</div>
                        <div class="info-value">{{ company.investors }}</div>
                    </div>
                    {% endif %}
                    {% if company.founded_date != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Founded Date</div>
                        <div class="info-value">{{ company.founded_date }}</div>
                    </div>
                    {% endif %}
                    {% if company.employee_count != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Employee Count</div>
                        <div class="info-value">{{ company.employee_count }}</div>
                    </div>
                    {% endif %}
                    {% if company.website != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Website</div>
                        <div class="info-value"><a href="{{ company.website }}" target="_blank">{{ company.website }}</a></div>
                    </div>
                    {% endif %}
                    {% if company.industry != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Industry</div>
                        <div class="info-value">{{ company.industry }}</div>
                    </div>
                    {% endif %}
                    {% if company.headquarters != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Headquarters</div>
                        <div class="info-value">{{ company.headquarters }}</div>
                    </div>
                    {% endif %}
                    {% if company.contact_info != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Contact Info</div>
                        <div class="info-value">{{ company.contact_info }}</div>
                    </div>
                    {% endif %}
                    {% if company.social_media != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Social Media</div>
                        <div class="info-value">{{ company.social_media }}</div>
                    </div>
                    {% endif %}
                    {% if company.recent_news != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Recent News</div>
                        <div class="info-value">{{ company.recent_news }}</div>
                    </div>
                    {% endif %}
                    {% if company.key_people != 'N/A' %}
                    <div class="info-item">
                        <div class="info-label">Key People</div>
                        <div class="info-value">{{ company.key_people }}</div>
                    </div>
                    {% endif %}
                </div>
            </div>
            {% endfor %}
        {% else %}
            <div class="no-data">
                <h3>No company data available</h3>
                <p>Use the form above to scrape company data from Crunchbase.</p>
            </div>
        {% endif %}
    </div>

    <script>
        $(document).ready(function() {
            const socket = io();

            $('#scrape-form').on('submit', function(e) {
                e.preventDefault();

                const companyName = $('#company_name').val().trim();
                if (!companyName) {
                    showStatus('Please provide a company name', 'error');
                    return;
                }

                // Reset UI state for new scrape
                resetUI();

                // Disable form and show loading
                $('#scrape-btn').prop('disabled', true).text('Scraping...');
                $('#loading').show();
                $('#status').hide();
                $('#progress-container').show();
                $('#progress-fill').css('width', '0%');
                $('#progress-text').text('Initializing...');

                // Send AJAX request
                $.ajax({
                    url: '/scrape',
                    method: 'POST',
                    data: { company_name: companyName },
                    success: function(response) {
                        if (response.success) {
                            showStatus(response.message, 'success');
                        } else {
                            showStatus(response.message, 'error');
                        }
                    },
                    error: function(xhr, status, error) {
                        showStatus('An error occurred while scraping. Please try again.', 'error');
                        console.error('AJAX Error:', error);
                        resetUI();
                    }
                });
            });

            // Socket.IO event listeners
            socket.on('progress', function(data) {
                $('#progress-text').text(data.message);
                if (data.percentage !== undefined) {
                    $('#progress-fill').css('width', data.percentage + '%');
                }
            });

            socket.on('scrape_complete', function(data) {
                $('#loading').hide();
                $('#progress-container').hide();
                $('#scrape-btn').prop('disabled', false).text('Scrape Company');
                updateResults(data.data);
                showStatus('Company data scraped successfully!', 'success');
            });

            socket.on('scrape_error', function(data) {
                $('#loading').hide();
                $('#progress-container').hide();
                $('#scrape-btn').prop('disabled', false).text('Scrape Company');
                showStatus('Error during scraping: ' + data.error, 'error');
            });

            function showStatus(message, type) {
                $('#status').removeClass('success error').addClass(type).text(message).show();
            }

            function resetUI() {
                $('#loading').hide();
                $('#progress-container').hide();
                $('#progress-fill').css('width', '0%');
                $('#progress-text').text('Initializing...');
                $('#status').hide();
                $('#scrape-btn').prop('disabled', false).text('Scrape Company');
                $('#results-container').html(`
                    <div class="no-data">
                        <h3>No company data available</h3>
                        <p>Use the form above to scrape company data from Crunchbase.</p>
                    </div>
                `);
            }

            function updateResults(data) {
                let html = '';
                if (data && data.length > 0) {
                    data.forEach(function(company) {
                        html += `
                            <div class="company-card">
                                <div class="company-name">${company.company_name || 'N/A'}</div>
                                <div class="company-info">
                                    <div class="info-item">
                                        <div class="info-label">Location</div>
                                        <div class="info-value">${company.location || 'N/A'}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Description</div>
                                        <div class="info-value">${company.description || 'N/A'}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Funding Details</div>
                                        <div class="info-value">${company.funding_details || 'N/A'}</div>
                                    </div>
                                    <div class="info-item">
                                        <div class="info-label">Investors</div>
                                        <div class="info-value">${company.investors || 'N/A'}</div>
                                    </div>
                                    ${company.founded_date && company.founded_date !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Founded Date</div>
                                        <div class="info-value">${company.founded_date}</div>
                                    </div>
                                    ` : ''}
                                    ${company.employee_count && company.employee_count !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Employee Count</div>
                                        <div class="info-value">${company.employee_count}</div>
                                    </div>
                                    ` : ''}
                                    ${company.website && company.website !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Website</div>
                                        <div class="info-value"><a href="${company.website}" target="_blank">${company.website}</a></div>
                                    </div>
                                    ` : ''}
                                    ${company.industry && company.industry !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Industry</div>
                                        <div class="info-value">${company.industry}</div>
                                    </div>
                                    ` : ''}
                                    ${company.headquarters && company.headquarters !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Headquarters</div>
                                        <div class="info-value">${company.headquarters}</div>
                                    </div>
                                    ` : ''}
                                    ${company.contact_info && company.contact_info !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Contact Info</div>
                                        <div class="info-value">${company.contact_info}</div>
                                    </div>
                                    ` : ''}
                                    ${company.social_media && company.social_media !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Social Media</div>
                                        <div class="info-value">${company.social_media}</div>
                                    </div>
                                    ` : ''}
                                    ${company.recent_news && company.recent_news !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Recent News</div>
                                        <div class="info-value">${company.recent_news}</div>
                                    </div>
                                    ` : ''}
                                    ${company.key_people && company.key_people !== 'N/A' ? `
                                    <div class="info-item">
                                        <div class="info-label">Key People</div>
                                        <div class="info-value">${company.key_people}</div>
                                    </div>
                                    ` : ''}
                                </div>
                            </div>
                        `;
                    });
                } else {
                    html = `
                        <div class="no-data">
                            <h3>No company data available</h3>
                            <p>Use the form above to scrape company data from Crunchbase.</p>
                        </div>
                    `;
                }
                $('#results-container').html(html);
            }
        });
    </script>
</body>
</html>
"""

def load_company_data():
    """Load company data from JSON file"""
    try:
        if os.path.exists('company_data.json'):
            with open('company_data.json', 'r', encoding='utf-8') as f:
                data = json.load(f)
                return [data]  # Return as list for template
        return []
    except Exception as e:
        logger.error(f"Error loading company data: {e}")
        return []

def progress_callback(step, message, percentage=None):
    """Callback function to handle progress updates via SocketIO"""
    socketio.emit('progress', {
        'step': step,
        'message': message,
        'percentage': percentage
    })
    logger.info(f"Progress: {step} - {message}")

@socketio.on('connect')
def handle_connect():
    logger.info("Client connected to dashboard")

@socketio.on('disconnect')
def handle_disconnect():
    logger.info("Client disconnected from dashboard")

@app.route('/', methods=['GET'])
def dashboard():
    companies = load_company_data()
    return render_template_string(HTML_TEMPLATE, companies=companies, status=None, status_type=None)

@app.route('/scrape', methods=['POST'])
def scrape():
    company_name = request.form.get('company_name')
    if not company_name:
        return jsonify({'success': False, 'message': 'Please provide a company name', 'data': []})

    # Clean and format company name for URL
    company_slug = company_name.lower().strip().replace(' ', '-').replace('&', 'and')
    url = f"https://crunchbase.com/organization/{company_slug}"

    logger.info(f"Generated URL: {url} for company: {company_name}")

    try:
        # Import scraper function
        from scraper_multisource import scrape_crunchbase_company_multisource

        # Run scraper in a separate thread to avoid blocking
        def run_scraper():
            global scraped_data
            try:
                logger.info(f"Starting scrape for company: {company_name}")
                result = scrape_crunchbase_company_multisource(company_name, url, progress_callback)
                scraped_data = [result] if result else []
                logger.info("Scraping completed successfully")
                # Emit completion event
                socketio.emit('scrape_complete', {'data': scraped_data})
            except Exception as e:
                logger.error(f"Error in scraper thread: {e}")
                scraped_data = []
                socketio.emit('scrape_error', {'error': str(e)})

        scraper_thread = threading.Thread(target=run_scraper)
        scraper_thread.daemon = True
        scraper_thread.start()

        # Return immediately - progress will be sent via SocketIO
        return jsonify({'success': True, 'message': 'Scraping started. Progress updates will appear below.', 'data': []})

    except Exception as e:
        logger.error(f"Error during scraping: {e}")
        return jsonify({'success': False, 'message': f'Error scraping data: {str(e)}', 'data': []})

if __name__ == '__main__':
    socketio.run(app, debug=False, host='localhost', port=5000)
