import os
import sqlite3
from functools import wraps
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, g
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'wanderlust_super_secret_key_change_in_prod')
DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'travel.db')

# --- Database Helpers ---
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    with app.app_context():
        db = get_db()
        cursor = db.cursor()
        
        # Users Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                phone TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                is_admin INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Destinations Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS destinations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                country TEXT NOT NULL,
                region TEXT NOT NULL,
                description TEXT NOT NULL,
                image_url TEXT NOT NULL,
                rating REAL DEFAULT 4.8,
                best_season TEXT NOT NULL
            )
        ''')
        
        # Packages Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS packages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                destination_id INTEGER NOT NULL,
                title TEXT NOT NULL,
                duration TEXT NOT NULL,
                price REAL NOT NULL,
                highlights TEXT NOT NULL,
                image_url TEXT NOT NULL,
                category TEXT NOT NULL,
                FOREIGN KEY (destination_id) REFERENCES destinations (id)
            )
        ''')
        
        # Bookings Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                package_id INTEGER NOT NULL,
                travel_date TEXT NOT NULL,
                guests INTEGER NOT NULL,
                total_price REAL NOT NULL,
                special_requests TEXT,
                status TEXT DEFAULT 'Confirmed',
                booked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (id),
                FOREIGN KEY (package_id) REFERENCES packages (id)
            )
        ''')
        
        # Contact Messages Table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                subject TEXT NOT NULL,
                message TEXT NOT NULL,
                submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Seed Admin User if not exists
        cursor.execute("SELECT * FROM users WHERE email = 'admin@wanderlust.com'")
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO users (full_name, email, phone, password_hash, is_admin) VALUES (?, ?, ?, ?, ?)",
                ('System Admin', 'admin@wanderlust.com', '+91 98765 43210', generate_password_hash('admin123'), 1)
            )
            
        # Seed Demo Traveler if not exists
        cursor.execute("SELECT * FROM users WHERE email = 'traveler@example.com'")
        if not cursor.fetchone():
            cursor.execute(
                "INSERT INTO users (full_name, email, phone, password_hash, is_admin) VALUES (?, ?, ?, ?, ?)",
                ('Aarav Sharma', 'traveler@example.com', '+91 91234 56789', generate_password_hash('pass123'), 0)
            )

        # Seed Destinations if empty
        cursor.execute("SELECT COUNT(*) FROM destinations")
        if cursor.fetchone()[0] == 0:
            destinations_data = [
                ('Santorini', 'Greece', 'Europe', 'Iconic whitewashed cliffside villages overlooking the deep blue Aegean Sea, volcanic beaches, and world-famous sunsets.', 'https://images.unsplash.com/photo-1613395877344-13d4a8e0d49e?auto=format&fit=crop&w=900&q=80', 4.9, 'April - October'),
                ('Kyoto', 'Japan', 'Asia', 'Ancient Buddhist temples, serene bamboo forests, traditional wooden machiya houses, and cherry blossom gardens.', 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=900&q=80', 4.9, 'March - May'),
                ('Manali & Leh', 'India', 'Asia', 'Snow-capped Himalayan peaks, high-altitude mountain passes, turquoise alpine lakes, and thrilling adventure trails.', 'https://images.unsplash.com/photo-1626621341517-bbf3d9990a23?auto=format&fit=crop&w=900&q=80', 4.8, 'May - September'),
                ('Swiss Alps', 'Switzerland', 'Europe', 'Scenic glacier express trains, emerald valleys, luxury chalet resorts, and pristine alpine ski slopes.', 'https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?auto=format&fit=crop&w=900&q=80', 4.9, 'December - March'),
                ('Bali', 'Indonesia', 'Asia', 'Lush terraced rice paddies in Ubud, sacred clifftop temples, coral reefs, and tranquil beachfront resorts.', 'https://images.unsplash.com/photo-1537996194471-e657df975ab4?auto=format&fit=crop&w=900&q=80', 4.7, 'April - October'),
                ('Amalfi Coast', 'Italy', 'Europe', 'Pastel-colored coastal towns perched above Mediterranean cliffs, lemon groves, and authentic Italian cuisine.', 'https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=900&q=80', 4.8, 'May - September')
            ]
            cursor.executemany(
                "INSERT INTO destinations (name, country, region, description, image_url, rating, best_season) VALUES (?, ?, ?, ?, ?, ?, ?)",
                destinations_data
            )

        # Seed Packages if empty
        cursor.execute("SELECT COUNT(*) FROM packages")
        if cursor.fetchone()[0] == 0:
            packages_data = [
                (1, 'Aegean Sunset Romance', '6 Days / 5 Nights', 1450.00, 'Caldera Luxury Suite, Private Sunset Catamaran Cruise, Oia Wine Tasting, Airport Transfers', 'https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=900&q=80', 'Luxury'),
                (2, 'Cultural Heritage & Zen', '7 Days / 6 Nights', 1680.00, 'Arashiyama Bamboo Tour, Tea Ceremony Experience, Fushimi Inari Sunrise Walk, Bullet Train Pass', 'https://images.unsplash.com/photo-1528360983277-13d401cdc186?auto=format&fit=crop&w=900&q=80', 'Cultural'),
                (3, 'Himalayan Expedition', '8 Days / 7 Nights', 650.00, 'Pangong Lake Camping, Khardung La Pass Drive, River Rafting in Kullu, Bonfire Nights', 'https://images.unsplash.com/photo-1506905925346-21bda4d32df4?auto=format&fit=crop&w=900&q=80', 'Adventure'),
                (4, 'Alpine Panorama Escape', '5 Days / 4 Nights', 1950.00, 'Jungfraujoch Top of Europe Ticket, Glacier Express First Class, Interlaken Lake Cruise', 'https://images.unsplash.com/photo-1527668752968-14dc70a27c95?auto=format&fit=crop&w=900&q=80', 'Luxury'),
                (5, 'Tropical Wellness Retreat', '6 Days / 5 Nights', 890.00, 'Ubud Jungle Villa, Balinese Spa & Yoga, Nusa Penida Snorkeling, Uluwatu Fire Dance', 'https://images.unsplash.com/photo-1518548419970-58e3b4079ab2?auto=format&fit=crop&w=900&q=80', 'Relaxation'),
                (6, 'Mediterranean Coastal Drive', '7 Days / 6 Nights', 1720.00, 'Positano Cliffside Hotel, Capri Blue Grotto Boat Tour, Naples Pizza Masterclass', 'https://images.unsplash.com/photo-1516483638261-f4dbaf036963?auto=format&fit=crop&w=900&q=80', 'Cultural')
            ]
            cursor.executemany(
                "INSERT INTO packages (destination_id, title, duration, price, highlights, image_url, category) VALUES (?, ?, ?, ?, ?, ?, ?)",
                packages_data
            )
            
        db.commit()

# --- Auth Decorators ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session or not session.get('is_admin'):
            flash('Admin privileges required to access the dashboard.', 'danger')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---
@app.route('/')
def index():
    db = get_db()
    destinations = db.execute("SELECT * FROM destinations LIMIT 3").fetchall()
    packages = db.execute('''
        SELECT p.*, d.name as destination_name, d.country 
        FROM packages p JOIN destinations d ON p.destination_id = d.id 
        LIMIT 3
    ''').fetchall()
    return render_template('index.html', destinations=destinations, packages=packages)

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form.get('full_name').strip()
        email = request.form.get('email').strip().lower()
        phone = request.form.get('phone').strip()
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')

        if not all([full_name, email, phone, password]):
            flash('All fields are required.', 'danger')
            return redirect(url_for('register'))

        if password != confirm_password:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))

        db = get_db()
        existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
        if existing:
            flash('Email is already registered. Please log in.', 'warning')
            return redirect(url_for('login'))

        db.execute(
            "INSERT INTO users (full_name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
            (full_name, email, phone, generate_password_hash(password))
        )
        db.commit()
        flash('Registration successful! Welcome to Wanderlust. Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email').strip().lower()
        password = request.form.get('password')

        db = get_db()
        user = db.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['user_name'] = user['full_name']
            session['user_email'] = user['email']
            session['is_admin'] = bool(user['is_admin'])
            flash(f"Welcome back, {user['full_name']}!", 'success')
            if user['is_admin']:
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('index'))
        else:
            flash('Invalid email or password.', 'danger')

    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out safely.', 'info')
    return redirect(url_for('index'))

@app.route('/destinations')
def destinations():
    db = get_db()
    region = request.args.get('region', 'All')
    if region != 'All':
        dest_list = db.execute("SELECT * FROM destinations WHERE region = ?", (region,)).fetchall()
    else:
        dest_list = db.execute("SELECT * FROM destinations").fetchall()
    return render_template('destinations.html', destinations=dest_list, current_region=region)

@app.route('/packages')
def packages():
    db = get_db()
    category = request.args.get('category', 'All')
    dest_id = request.args.get('destination_id')
    
    query = '''
        SELECT p.*, d.name as destination_name, d.country 
        FROM packages p JOIN destinations d ON p.destination_id = d.id
        WHERE 1=1
    '''
    params = []
    if category != 'All':
        query += " AND p.category = ?"
        params.append(category)
    if dest_id:
        query += " AND p.destination_id = ?"
        params.append(dest_id)
        
    pkg_list = db.execute(query, params).fetchall()
    return render_template('packages.html', packages=pkg_list, current_category=category)

@app.route('/book', methods=['GET', 'POST'])
@app.route('/book/<int:package_id>', methods=['GET', 'POST'])
@login_required
def book(package_id=None):
    db = get_db()
    all_packages = db.execute('''
        SELECT p.*, d.name as destination_name, d.country 
        FROM packages p JOIN destinations d ON p.destination_id = d.id
    ''').fetchall()
    
    selected_package = None
    if package_id:
        selected_package = db.execute('''
            SELECT p.*, d.name as destination_name, d.country 
            FROM packages p JOIN destinations d ON p.destination_id = d.id
            WHERE p.id = ?
        ''', (package_id,)).fetchone()

    if request.method == 'POST':
        pkg_id = int(request.form.get('package_id'))
        travel_date = request.form.get('travel_date')
        guests = int(request.form.get('guests', 1))
        special_requests = request.form.get('special_requests', '').strip()

        pkg = db.execute("SELECT * FROM packages WHERE id = ?", (pkg_id,)).fetchone()
        if not pkg:
            flash('Selected package not found.', 'danger')
            return redirect(url_for('packages'))

        total_price = pkg['price'] * guests
        db.execute('''
            INSERT INTO bookings (user_id, package_id, travel_date, guests, total_price, special_requests)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], pkg_id, travel_date, guests, total_price, special_requests))
        db.commit()

        flash('Your trip is booked! Check details in My Bookings.', 'success')
        return redirect(url_for('my_bookings'))

    return render_template('book.html', packages=all_packages, selected_package=selected_package)

@app.route('/my-bookings')
@login_required
def my_bookings():
    db = get_db()
    bookings_list = db.execute('''
        SELECT b.*, p.title as package_title, p.duration, p.image_url, d.name as destination_name, d.country
        FROM bookings b
        JOIN packages p ON b.package_id = p.id
        JOIN destinations d ON p.destination_id = d.id
        WHERE b.user_id = ?
        ORDER BY b.booked_at DESC
    ''', (session['user_id'],)).fetchall()
    return render_template('my_bookings.html', bookings=bookings_list)

@app.route('/cancel-booking/<int:booking_id>', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (booking_id, session['user_id'])).fetchone()
    if booking:
        db.execute("UPDATE bookings SET status = 'Cancelled' WHERE id = ?", (booking_id,))
        db.commit()
        flash('Booking has been cancelled.', 'info')
    return redirect(url_for('my_bookings'))

@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        name = request.form.get('name').strip()
        email = request.form.get('email').strip()
        subject = request.form.get('subject').strip()
        message = request.form.get('message').strip()

        if not all([name, email, subject, message]):
            flash('Please fill in all fields.', 'danger')
            return redirect(url_for('contact'))

        db = get_db()
        db.execute(
            "INSERT INTO messages (name, email, subject, message) VALUES (?, ?, ?, ?)",
            (name, email, subject, message)
        )
        db.commit()
        flash('Message sent to Admin! We will get back to you within 24 hours.', 'success')
        return redirect(url_for('contact'))

    return render_template('contact.html')

# --- Admin Dashboard & Database Inspector ---
@app.route('/admin')
@admin_required
def admin_dashboard():
    db = get_db()
    users = db.execute("SELECT id, full_name, email, phone, is_admin, created_at FROM users ORDER BY id DESC").fetchall()
    destinations = db.execute("SELECT * FROM destinations ORDER BY id DESC").fetchall()
    packages = db.execute('''
        SELECT p.*, d.name as destination_name 
        FROM packages p JOIN destinations d ON p.destination_id = d.id 
        ORDER BY p.id DESC
    ''').fetchall()
    bookings = db.execute('''
        SELECT b.*, u.full_name as user_name, u.email as user_email, p.title as package_title
        FROM bookings b
        JOIN users u ON b.user_id = u.id
        JOIN packages p ON b.package_id = p.id
        ORDER BY b.booked_at DESC
    ''').fetchall()
    messages = db.execute("SELECT * FROM messages ORDER BY submitted_at DESC").fetchall()

    total_revenue = sum(b['total_price'] for b in bookings if b['status'] == 'Confirmed')
    
    stats = {
        'users_count': len(users),
        'bookings_count': len(bookings),
        'packages_count': len(packages),
        'messages_count': len(messages),
        'revenue': total_revenue
    }
    return render_template(
        'admin.html',
        stats=stats,
        users=users,
        destinations=destinations,
        packages=packages,
        bookings=bookings,
        messages=messages
    )

@app.route('/admin/add-package', methods=['POST'])
@admin_required
def admin_add_package():
    db = get_db()
    dest_id = int(request.form.get('destination_id'))
    title = request.form.get('title').strip()
    duration = request.form.get('duration').strip()
    price = float(request.form.get('price'))
    category = request.form.get('category').strip()
    highlights = request.form.get('highlights').strip()
    image_url = request.form.get('image_url').strip() or 'https://images.unsplash.com/photo-1469854523086-cc02fe5d8800?auto=format&fit=crop&w=900&q=80'

    db.execute('''
        INSERT INTO packages (destination_id, title, duration, price, highlights, image_url, category)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', (dest_id, title, duration, price, highlights, image_url, category))
    db.commit()
    flash('New travel package added to database!', 'success')
    return redirect(url_for('admin_dashboard'))

@app.route('/admin/booking-status/<int:booking_id>', methods=['POST'])
@admin_required
def admin_update_booking(booking_id):
    new_status = request.form.get('status')
    db = get_db()
    db.execute("UPDATE bookings SET status = ? WHERE id = ?", (new_status, booking_id))
    db.commit()
    flash(f'Booking #{booking_id} updated to {new_status}.', 'success')
    return redirect(url_for('admin_dashboard'))

init_db()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(debug=True, host='0.0.0.0', port=port)
