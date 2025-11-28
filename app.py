from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from database import db, Product, PriceHistory
from scraper import scrape_product, search_amazon, search_flipkart
from email_alert import send_test_email
from scheduler import check_prices, run_scheduler
import threading
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your-secret-key-change-this'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///price_tracker.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

with app.app_context():
    db.create_all()

@app.route('/')
def index():
    """Home page with search"""
    return render_template('index.html')

@app.route('/search', methods=['POST'])
def search_products():
    """Search for products across multiple sites"""
    query = request.form.get('query')
    
    if not query:
        flash('Please enter a search term', 'error')
        return redirect(url_for('index'))
    
    results = []
    
    # Get up to 20 results from each site (40 total)
    amazon_results = search_amazon(query, max_results=20)
    if amazon_results:
        results.extend(amazon_results)
    
    flipkart_results = search_flipkart(query, max_results=20)
    if flipkart_results:
        results.extend(flipkart_results)
    
    # Remove duplicates and sort by price
    results = [r for r in results if r and r.get('price')]
    results.sort(key=lambda x: x['price'])
    
    return render_template('index.html', results=results, query=query)


@app.route('/fetch_preview', methods=['POST'])
def fetch_preview():
    """Fetch product details from URL for preview"""
    url = request.form.get('url')
    
    if not url:
        return jsonify({'success': False, 'message': 'URL is required'})
    
    data = scrape_product(url)
    
    if data and data['price']:
        return jsonify({
            'success': True,
            'name': data['name'],
            'price': data['price'],
            'website': data['website'],
            'url': url
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Could not fetch product details. Please check the URL.'
        })

@app.route('/products')
def products():
    """View all tracked products"""
    all_products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('products.html', products=all_products)

@app.route('/add_product', methods=['GET', 'POST'])
def add_product():
    """Add a product to track"""
    if request.method == 'POST':
        url = request.form.get('url')
        target_price = float(request.form.get('target_price'))
        email = request.form.get('email')
        
        data = scrape_product(url)
        
        if data:
            product = Product(
                name=data['name'],
                url=url,
                website=data['website'],
                current_price=data['price'],
                target_price=target_price,
                user_email=email
            )
            
            db.session.add(product)
            db.session.flush()
            
            if data['price']:
                history = PriceHistory(product_id=product.id, price=data['price'])
                db.session.add(history)
            
            db.session.commit()
            
            flash('Product added successfully!', 'success')
            return redirect(url_for('products'))
        else:
            flash('Could not fetch product details. Please check the URL.', 'error')
    
    return render_template('add_product.html')

@app.route('/delete_product/<int:id>')
def delete_product(id):
    """Delete a tracked product"""
    product = Product.query.get_or_404(id)
    
    PriceHistory.query.filter_by(product_id=id).delete()
    
    db.session.delete(product)
    db.session.commit()
    
    flash('Product removed from tracking', 'success')
    return redirect(url_for('products'))

@app.route('/update_target/<int:id>', methods=['POST'])
def update_target(id):
    """Update target price for a product"""
    product = Product.query.get_or_404(id)
    new_target = float(request.form.get('target_price'))
    
    product.target_price = new_target
    product.alert_sent = False
    
    db.session.commit()
    
    flash('Target price updated!', 'success')
    return redirect(url_for('products'))

@app.route('/check_now/<int:id>')
def check_now(id):
    """Manually check price for a specific product"""
    product = Product.query.get_or_404(id)
    
    data = scrape_product(product.url)
    
    if data and data['price']:
        product.current_price = data['price']
        product.last_checked = datetime.utcnow()
        
        history = PriceHistory(product_id=product.id, price=data['price'])
        db.session.add(history)
        db.session.commit()
        
        flash(f'Price updated: ₹{data["price"]}', 'success')
    else:
        flash('Could not fetch current price', 'error')
    
    return redirect(url_for('products'))

@app.route('/test_email', methods=['POST'])
def test_email():
    """Send a test email"""
    email = request.form.get('email')
    success = send_test_email(email)
    
    if success:
        return jsonify({'status': 'success', 'message': 'Test email sent!'})
    else:
        return jsonify({'status': 'error', 'message': 'Failed to send email'}), 500

@app.route('/price_history/<int:id>')
def price_history(id):
    """Get price history for a product"""
    history = PriceHistory.query.filter_by(product_id=id).order_by(PriceHistory.timestamp).all()
    
    data = {
        'dates': [h.timestamp.strftime('%Y-%m-%d %H:%M') for h in history],
        'prices': [h.price for h in history]
    }
    
    return jsonify(data)

if __name__ == '__main__':
    scheduler_thread = threading.Thread(target=run_scheduler, args=(app,), daemon=True)
    scheduler_thread.start()
    
    app.run(debug=True, port=5000)
