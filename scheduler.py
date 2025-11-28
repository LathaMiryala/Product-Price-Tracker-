import schedule
import time
from datetime import datetime
from database import db, Product, PriceHistory
from scraper import scrape_product
from email_alert import send_price_alert

def check_prices(app):
    """Check all tracked products and send alerts if needed"""
    with app.app_context():
        products = Product.query.all()
        
        for product in products:
            print(f"Checking: {product.name}")
            
            data = scrape_product(product.url)
            
            if data and data['price']:
                current_price = data['price']
                
                product.current_price = current_price
                product.last_checked = datetime.utcnow()
                
                history = PriceHistory(product_id=product.id, price=current_price)
                db.session.add(history)
                
                if current_price <= product.target_price and not product.alert_sent:
                    success = send_price_alert(
                        product.user_email,
                        product.name,
                        current_price,
                        product.target_price,
                        product.url
                    )
                    
                    if success:
                        product.alert_sent = True
                        print(f"Alert sent for {product.name}")
                
                db.session.commit()
                print(f"Updated: {product.name} - ₹{current_price}")
            
            time.sleep(2)

def run_scheduler(app):
    """Run the scheduler in background"""
    schedule.every(6).hours.do(lambda: check_prices(app))
    
    print("Scheduler started. Checking prices every 6 hours...")
    
    while True:
        schedule.run_pending()
        time.sleep(60)
