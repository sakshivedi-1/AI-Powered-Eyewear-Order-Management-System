import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

def send_breach_alert(order, probability):
    email_user = os.environ.get('EMAIL_USER')
    email_pass = os.environ.get('EMAIL_PASS')
    email_to = os.environ.get('EMAIL_TO')
    
    if not email_user or not email_pass or not email_to:
        print("[AlertService] Email credentials not configured. Skipping email.")
        return

    msg = MIMEMultipart()
    msg['From'] = email_user
    msg['To'] = email_to
    msg['Subject'] = f"🚨 URGENT: SLA Breach Risk ({probability}%) - Order {order['id']}"

    body = f"""
    <h2>SLA Breach Warning</h2>
    <p>Order <strong>{order['id']}</strong> for customer <strong>{order['customer_name']}</strong> is at <strong>{probability}%</strong> breach probability.</p>
    <ul>
        <li><strong>Current Status:</strong> {order['status']}</li>
        <li><strong>Lens Type:</strong> {order['lens_type']}</li>
        <li><strong>Store:</strong> {order['store_location']}</li>
        <li><strong>Time Remaining:</strong> Needs immediate attention.</li>
    </ul>
    <p>Please log in to the Order Management System to review.</p>
    """
    
    msg.attach(MIMEText(body, 'html'))
    
    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(email_user, email_pass)
        text = msg.as_string()
        server.sendmail(email_user, email_to, text)
        server.quit()
        print(f"[AlertService] Email sent successfully for {order['id']}")
    except Exception as e:
        print(f"[AlertService] Failed to send email for {order['id']}: {e}")
        raise e
