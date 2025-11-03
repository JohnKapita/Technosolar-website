from flask import Flask, render_template, request, redirect, url_for, session, flash, g
import sqlite3
import os
from functools import wraps
from datetime import datetime
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'technosolar-cms-secret-2024'  # Change in production!

# Configuration
app.config['UPLOAD_FOLDER'] = 'static/images/uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'svg'}

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Database connection
def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect('technosolar.db')
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error):
    if hasattr(g, 'db'):
        g.db.close()

# Admin login required decorator
def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'admin' not in session:
            return redirect(url_for('admin_login'))
        return f(*args, **kwargs)
    return decorated_function

# Initialize database
def init_db():
    with app.app_context():
        db = get_db()
        c = db.cursor()
        
        # Reviews table
        c.execute('''CREATE TABLE IF NOT EXISTS reviews
                     (id INTEGER PRIMARY KEY, name TEXT, rating INTEGER, text TEXT, 
                     approved INTEGER DEFAULT 1, created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Portfolio table
        c.execute('''CREATE TABLE IF NOT EXISTS portfolio
                     (id INTEGER PRIMARY KEY, title TEXT, description TEXT, category TEXT,
                     image_path TEXT, featured INTEGER DEFAULT 0, created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        # Brands table
        c.execute('''CREATE TABLE IF NOT EXISTS brands
                     (id INTEGER PRIMARY KEY, name TEXT, description TEXT, category TEXT,
                     logo_path TEXT, featured INTEGER DEFAULT 1, display_order INTEGER DEFAULT 0)''')
        
        # CMS Tables
        c.execute('''CREATE TABLE IF NOT EXISTS pages
                     (id INTEGER PRIMARY KEY, title TEXT, slug TEXT, content TEXT, 
                     meta_title TEXT, meta_description TEXT, active INTEGER DEFAULT 1,
                     created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS sections
                     (id INTEGER PRIMARY KEY, page_id INTEGER, section_type TEXT, 
                     title TEXT, content TEXT, image_path TEXT, display_order INTEGER, 
                     active INTEGER DEFAULT 1)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS media
                     (id INTEGER PRIMARY KEY, filename TEXT, filepath TEXT, alt_text TEXT,
                     file_type TEXT, upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS site_settings
                     (id INTEGER PRIMARY KEY, setting_key TEXT UNIQUE, setting_value TEXT)''')
        
        # Insert default settings
        default_settings = [
            ('site_title', 'TechnoSolar'),
            ('company_phone', '+27 XXX XXX XXXX'),
            ('company_email', 'info@technosolar.co.za'),
            ('company_address', 'Your Address Here'),
            ('primary_color', '#3C8842'),
            ('secondary_color', '#001E45'),
            ('hero_title', 'Industrial Experience, Residential Focus'),
            ('hero_subtitle', 'Let us help you feel positive about energy for a change'),
            ('cta_text', 'Get Free Quote')
        ]
        
        c.executemany('''INSERT OR IGNORE INTO site_settings (setting_key, setting_value) 
                         VALUES (?, ?)''', default_settings)
        
        # Insert default pages
        default_pages = [
            ('Home', 'home', '<p>Welcome to TechnoSolar</p>', 'TechnoSolar - Solar Solutions', 'Professional solar installations'),
            ('Solar Installation', 'solar-installation', '<p>Solar Installation content</p>', 'Solar Installation - TechnoSolar', 'Professional solar installation services'),
            ('EV Charging', 'ev-charging', '<p>EV Charging content</p>', 'EV Charging - TechnoSolar', 'Electric vehicle charging solutions'),
            ('Smart Home', 'smart-home', '<p>Smart Home content</p>', 'Smart Home - TechnoSolar', 'Smart home integration services'),
            ('Portfolio', 'portfolio', '<p>Portfolio content</p>', 'Portfolio - TechnoSolar', 'Our solar installation portfolio')
        ]
        
        c.executemany('''INSERT OR IGNORE INTO pages (title, slug, content, meta_title, meta_description) 
                         VALUES (?, ?, ?, ?, ?)''', default_pages)
        
        db.commit()

# Helper function to get settings
def get_setting(key, default=None):
    db = get_db()
    c = db.cursor()
    c.execute("SELECT setting_value FROM site_settings WHERE setting_key = ?", (key,))
    result = c.fetchone()
    return result[0] if result else default

# Dynamic route for pages
@app.route('/<slug>')
def dynamic_page(slug):
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM pages WHERE slug = ? AND active = 1", (slug,))
    page = c.fetchone()
    
    if page:
        return render_template('dynamic_page.html', page=page)
    else:
        return render_template('404.html'), 404

# Your existing routes (updated to use database)
@app.route('/')
def home():
    db = get_db()
    c = db.cursor()
    
    # Get reviews for home page
    c.execute("SELECT * FROM reviews WHERE approved = 1 ORDER BY created_date DESC LIMIT 5")
    reviews = c.fetchall()
    
    # Get homepage content
    c.execute("SELECT * FROM pages WHERE slug = 'home'")
    home_page = c.fetchone()
    
    # Convert reviews to list of dicts
    review_list = []
    for review in reviews:
        review_list.append({
            'id': review['id'],
            'name': review['name'],
            'rating': review['rating'],
            'text': review['text'],
            'stars': '★' * review['rating'] + '☆' * (5 - review['rating'])
        })
    
    settings = {
        'hero_title': get_setting('hero_title'),
        'hero_subtitle': get_setting('hero_subtitle'),
        'cta_text': get_setting('cta_text')
    }
    
    return render_template('index.html', reviews=review_list, home_page=home_page, settings=settings)

@app.route('/solar-installation')
def solar_installation():
    return render_template('solar-installation.html')

@app.route('/ev-charging')
def ev_charging():
    return render_template('ev-charging.html')

@app.route('/smart-home')
def smart_home():
    return render_template('smart-home.html')

@app.route('/portfolio')
def portfolio():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM portfolio WHERE featured = 1 ORDER BY created_date DESC")
    portfolio_items = c.fetchall()
    return render_template('portfolio.html', portfolio=portfolio_items)

# ===== ADMIN ROUTES =====

@app.route('/admin', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        # Simple authentication - enhance for production
        if username == 'admin' and password == 'technosolar2024':
            session['admin'] = True
            session['username'] = username
            flash('Login successful!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid credentials. Please try again.', 'error')
    return render_template('admin/login.html')

@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    db = get_db()
    c = db.cursor()
    
    # Get counts for dashboard
    c.execute("SELECT COUNT(*) FROM reviews")
    total_reviews = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM portfolio")
    total_projects = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM brands")
    total_brands = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM pages")
    total_pages = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM media")
    total_media = c.fetchone()[0]
    
    c.execute("SELECT COUNT(*) FROM reviews WHERE approved = 0")
    pending_reviews = c.fetchone()[0]
    
    return render_template('admin/dashboard.html',
                         total_reviews=total_reviews,
                         total_projects=total_projects,
                         total_brands=total_brands,
                         total_pages=total_pages,
                         total_media=total_media,
                         pending_reviews=pending_reviews)

# Pages Management
@app.route('/admin/pages')
@admin_required
def manage_pages():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM pages ORDER BY title")
    pages = c.fetchall()
    return render_template('admin/pages.html', pages=pages)

@app.route('/admin/pages/edit/<int:page_id>', methods=['GET', 'POST'])
@admin_required
def edit_page(page_id):
    db = get_db()
    c = db.cursor()
    
    if request.method == 'POST':
        title = request.form['title']
        content = request.form['content']
        meta_title = request.form['meta_title']
        meta_description = request.form['meta_description']
        
        c.execute('''UPDATE pages SET title=?, content=?, meta_title=?, meta_description=?
                     WHERE id=?''', (title, content, meta_title, meta_description, page_id))
        db.commit()
        
        flash('Page updated successfully!', 'success')
        return redirect(url_for('manage_pages'))
    
    c.execute("SELECT * FROM pages WHERE id=?", (page_id,))
    page = c.fetchone()
    return render_template('admin/edit_page.html', page=page)

# Media Management
@app.route('/admin/media')
@admin_required
def manage_media():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM media ORDER BY upload_date DESC")
    media = c.fetchall()
    return render_template('admin/media.html', media=media)

@app.route('/admin/media/upload', methods=['POST'])
@admin_required
def upload_media():
    if 'file' not in request.files:
        flash('No file selected', 'error')
        return redirect(url_for('manage_media'))
    
    file = request.files['file']
    if file.filename == '':
        flash('No file selected', 'error')
        return redirect(url_for('manage_media'))
    
    if file and allowed_file(file.filename):
        filename = secure_filename(file.filename)
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)
        
        db = get_db()
        c = db.cursor()
        c.execute("INSERT INTO media (filename, filepath, alt_text, file_type) VALUES (?, ?, ?, ?)",
                 (filename, filepath, request.form.get('alt_text', ''), file.content_type))
        db.commit()
        
        flash('File uploaded successfully!', 'success')
    else:
        flash('Invalid file type. Allowed: png, jpg, jpeg, gif, svg', 'error')
    
    return redirect(url_for('manage_media'))

@app.route('/admin/media/delete/<int:media_id>')
@admin_required
def delete_media(media_id):
    db = get_db()
    c = db.cursor()
    
    # Get file path before deleting
    c.execute("SELECT filepath FROM media WHERE id=?", (media_id,))
    media = c.fetchone()
    
    if media:
        # Delete physical file
        try:
            os.remove(media['filepath'])
        except OSError:
            pass  # File might not exist
        
        # Delete database record
        c.execute("DELETE FROM media WHERE id=?", (media_id,))
        db.commit()
        flash('Media deleted successfully!', 'success')
    else:
        flash('Media not found!', 'error')
    
    return redirect(url_for('manage_media'))

# Settings Management
@app.route('/admin/settings', methods=['GET', 'POST'])
@admin_required
def admin_settings():
    db = get_db()
    c = db.cursor()
    
    if request.method == 'POST':
        # Update settings
        for key in ['site_title', 'company_phone', 'company_email', 'company_address', 
                   'primary_color', 'secondary_color', 'hero_title', 'hero_subtitle', 'cta_text']:
            value = request.form.get(key, '')
            c.execute("INSERT OR REPLACE INTO site_settings (setting_key, setting_value) VALUES (?, ?)", 
                     (key, value))
        
        db.commit()
        flash('Settings updated successfully!', 'success')
        return redirect(url_for('admin_settings'))
    
    c.execute("SELECT * FROM site_settings")
    settings_data = c.fetchall()
    settings = {row['setting_key']: row['setting_value'] for row in settings_data}
    return render_template('admin/settings.html', settings=settings)

# Existing review management routes (keep from previous version)
@app.route('/admin/reviews')
@admin_required
def manage_reviews():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM reviews ORDER BY created_date DESC")
    reviews = c.fetchall()
    return render_template('admin/reviews.html', reviews=reviews)

@app.route('/admin/reviews/add', methods=['GET', 'POST'])
@admin_required
def add_review():
    if request.method == 'POST':
        name = request.form['name']
        rating = int(request.form['rating'])
        text = request.form['text']
        approved = 1 if request.form.get('approved') else 0
        
        db = get_db()
        c = db.cursor()
        c.execute("INSERT INTO reviews (name, rating, text, approved) VALUES (?, ?, ?, ?)",
                 (name, rating, text, approved))
        db.commit()
        
        flash('Review added successfully!', 'success')
        return redirect(url_for('manage_reviews'))
    
    return render_template('admin/add_review.html')

@app.route('/admin/reviews/edit/<int:review_id>', methods=['GET', 'POST'])
@admin_required
def edit_review(review_id):
    db = get_db()
    c = db.cursor()
    
    if request.method == 'POST':
        name = request.form['name']
        rating = int(request.form['rating'])
        text = request.form['text']
        approved = 1 if request.form.get('approved') else 0
        
        c.execute("UPDATE reviews SET name=?, rating=?, text=?, approved=? WHERE id=?",
                 (name, rating, text, approved, review_id))
        db.commit()
        
        flash('Review updated successfully!', 'success')
        return redirect(url_for('manage_reviews'))
    
    c.execute("SELECT * FROM reviews WHERE id=?", (review_id,))
    review = c.fetchone()
    
    if not review:
        flash('Review not found!', 'error')
        return redirect(url_for('manage_reviews'))
    
    return render_template('admin/edit_review.html', review=review)

@app.route('/admin/reviews/delete/<int:review_id>')
@admin_required
def delete_review(review_id):
    db = get_db()
    c = db.cursor()
    c.execute("DELETE FROM reviews WHERE id=?", (review_id,))
    db.commit()
    
    flash('Review deleted successfully!', 'success')
    return redirect(url_for('manage_reviews'))

@app.route('/admin/portfolio')
@admin_required
def manage_portfolio():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM portfolio ORDER BY created_date DESC")
    portfolio = c.fetchall()
    return render_template('admin/portfolio.html', portfolio=portfolio)

@app.route('/admin/brands')
@admin_required
def manage_brands():
    db = get_db()
    c = db.cursor()
    c.execute("SELECT * FROM brands ORDER BY display_order, name")
    brands = c.fetchall()
    return render_template('admin/brands.html', brands=brands)

@app.route('/admin/logout')
def admin_logout():
    session.clear()
    flash('You have been logged out successfully.', 'success')
    return redirect(url_for('admin_login'))

if __name__ == '__main__':
    init_db()
    app.run(debug=True, host='0.0.0.0', port=5001)