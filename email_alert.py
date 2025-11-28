import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

# Email configuration
SMTP_SERVER = 'smtp.gmail.com'
SMTP_PORT = 587
SENDER_EMAIL = 'lathamiryala303@gmail.com'  # Change this
SENDER_PASSWORD = '@Shinnnnn08@'  # Use Gmail App Password

def send_price_alert(recipient_email, product_name, current_price, target_price, product_url):
    """Send email alert when price drops"""
    try:
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'🎉 Price Drop Alert: {product_name}'
        msg['From'] = SENDER_EMAIL
        msg['To'] = recipient_email
        
        text = f"""
        Great News! The price has dropped!
        
        Product: {product_name}
        Current Price: ₹{current_price:.2f}
        Your Target Price: ₹{target_price:.2f}
        
        Product URL: {product_url}
        
        Don't miss this deal!
        """
        
        html = f"""
        <html>
          <body style="font-family: Arial, sans-serif;">
            <h2 style="color: #4CAF50;">🎉 Price Drop Alert!</h2>
            <p>Great news! The product you're tracking has dropped to your target price.</p>
            <div style="background-color: #f4f4f4; padding: 15px; border-radius: 5px;">
              <h3>{product_name}</h3>
              <p><strong>Current Price:</strong> <span style="color: #4CAF50; font-size: 20px;">₹{current_price:.2f}</span></p>
              <p><strong>Your Target Price:</strong> ₹{target_price:.2f}</p>
              <p><a href="{product_url}" style="background-color: #4CAF50; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px;">View Product</a></p>
            </div>
            <p style="margin-top: 20px; color: #666;">Don't miss this opportunity!</p>
          </body>
        </html>
        """
        
        part1 = MIMEText(text, 'plain')
        part2 = MIMEText(html, 'html')
        msg.attach(part1)
        msg.attach(part2)
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, recipient_email, msg.as_string())
        
        print(f"Alert sent to {recipient_email}")
        return True
    
    except Exception as e:
        print(f"Error sending email: {e}")
        return False

def send_test_email(recipient_email):
    """Send a test email to verify configuration"""
    try:
        msg = MIMEText("This is a test email from Price Tracker. Your email alerts are configured correctly!")
        msg['Subject'] = 'Price Tracker - Test Email'
        msg['From'] = SENDER_EMAIL
        msg['To'] = recipient_email
        
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SENDER_EMAIL, SENDER_PASSWORD)
            server.sendmail(SENDER_EMAIL, recipient_email, msg.as_string())
        
        return True
    except Exception as e:
        print(f"Error sending test email: {e}")
        return False
