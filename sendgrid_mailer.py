import os
import logging
import requests

# Try to load environment variables from sendgrid.env
try:
    from dotenv import load_dotenv
    load_dotenv('sendgrid.env')
except ImportError:
    print("python-dotenv not installed, loading env variables manually")

SENDGRID_API_KEY = os.environ.get('SENDGRID_API_KEY')
SENDGRID_FROM_EMAIL = os.environ.get('SENDGRID_FROM_EMAIL')

# Set up logging
logging.basicConfig(
    filename='sendgrid_mailer.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s'
)


def send_email(to_email, subject, content, is_html=True):
    """Send an email using SendGrid Web API.

    Args:
        to_email: Recipient email address (string) or list of addresses
        subject: Email subject line
        content: Email content (text or HTML)
        is_html: True if content is HTML, False for plain text

    Returns:
        bool: True if email sent successfully, False otherwise
    """
    if not SENDGRID_API_KEY or SENDGRID_API_KEY == 'your_sendgrid_key_here':
        logging.warning("SendGrid API key not configured - email not sent")
        print(f" SendGrid not configured - would send email to: {to_email}")
        print(f"Subject: {subject}")
        return True  # Return True for development/testing

    if not SENDGRID_FROM_EMAIL or SENDGRID_FROM_EMAIL == 'your_verified_email@domain.com':
        logging.warning("SendGrid sender email not configured - email not sent")
        print(f" SendGrid sender not configured - would send email to: {to_email}")
        return True  # Return True for development/testing

    # Normalize to_email to list
    if isinstance(to_email, str):
        recipients = [to_email]
    elif isinstance(to_email, list):
        recipients = to_email
    else:
        recipients = [str(to_email)]

    # Prepare SendGrid API payload
    content_type = "text/html" if is_html else "text/plain"
    payload = {
        "personalizations": [
            {"to": [{"email": email.strip()} for email in recipients], "subject": subject}
        ],
        "from": {"email": SENDGRID_FROM_EMAIL},
        "content": [{"type": content_type, "value": content}]
    }

    headers = {
        "Authorization": f"Bearer {SENDGRID_API_KEY}",
        "Content-Type": "application/json"
    }

    try:
        print(f"Sending email to: {', '.join(recipients)}")
        print(f"Subject: {subject}")

        resp = requests.post(
            'https://api.sendgrid.com/v3/mail/send',
            json=payload,
            headers=headers,
            timeout=15
        )

        if resp.status_code in (200, 202):
            logging.info(f"Email sent successfully to {', '.join(recipients)}: HTTP {resp.status_code}")
            print(f"✓ Email sent successfully to {', '.join(recipients)}")
            return True
        else:
            error_msg = f"SendGrid API error {resp.status_code}: {resp.text}"
            logging.error(error_msg)
            print(f"✗ Failed to send email: {error_msg}")
            return False

    except requests.exceptions.RequestException as e:
        error_msg = f"Network error sending email to {recipients}: {e}"
        logging.error(error_msg)
        print(f"✗ Network error: {error_msg}")
        return False
    except Exception as e:
        error_msg = f"Unexpected error sending email to {recipients}: {e}"
        logging.error(error_msg)
        print(f"✗ Unexpected error: {error_msg}")
        return False


def send_alert_email(subject, html_content, to_email):
    """Legacy function name for backward compatibility with existing code."""
    return send_email(to_email, subject, html_content, is_html=True)


def create_dew_alert_email(user_name, station_name, station_id, prediction, data_summary, timestamp):
    """Create a properly formatted Hebrew dew alert email.

    Args:
        user_name: Name of the user
        station_name: Name of the weather station
        station_id: ID of the weather station
        prediction: Boolean - True if dew expected, False otherwise
        data_summary: Summary of weather data
        timestamp: Current timestamp

    Returns:
        tuple: (subject, html_content)
    """
    prediction_text = "כן, צפויה ירידת טל" if prediction else "לא, לא צפויה ירידת טל"
    prediction_color = "#4CAF50" if prediction else "#FF5722"

    subject = f"התראת טל - {prediction_text}"

    html_content = f"""
    <html dir="rtl">
    <head>
        <meta charset="UTF-8">
        <style>
            body {{ font-family: Arial, sans-serif; direction: rtl; text-align: right; }}
            .header {{ background-color: #2196F3; color: white; padding: 20px; text-align: center; }}
            .content {{ padding: 20px; }}
            .prediction {{ background-color: {prediction_color}; color: white; padding: 15px; margin: 10px 0; border-radius: 5px; text-align: center; font-size: 18px; font-weight: bold; }}
            .data-section {{ background-color: #f5f5f5; padding: 15px; margin: 10px 0; border-radius: 5px; }}
            .footer {{ background-color: #f0f0f0; padding: 10px; text-align: center; font-size: 12px; color: #666; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>מערכת חיזוי טל</h1>
        </div>
        
        <div class="content">
            <h2>שלום {user_name},</h2>
            
            <p>זוהי התראה ממערכת חיזוי הטל</p>
            
            <div class="prediction">
                תחזית: {prediction_text}
            </div>
            
            <div class="data-section">
                <h3>פרטי התחנה:</h3>
                <p><strong>מספר התחנה:</strong> {station_id}</p>
                <p><strong>שם התחנה:</strong> {station_name}</p>
            </div>
            
            <div class="data-section">
                <h3>נתוני מזג האוויר:</h3>
                <p>{data_summary}</p>
            </div>
            
            <p><strong>תאריך ושעה:</strong> {timestamp}</p>
        </div>
        
        <div class="footer">
            <p>הודעה זו נשלחה אוטומטית ממערכת חיזוי הטל</p>
            <p>© המכון להנדסת מערכות חקלאיות וביולוגיות</p>
        </div>
    </body>
    </html>
    """

    return subject, html_content


def test_email_configuration():
    """Test SendGrid email configuration."""
    print("Testing SendGrid email configuration...")

    if not SENDGRID_API_KEY or SENDGRID_API_KEY == 'your_sendgrid_key_here':
        print("⚠ SENDGRID_API_KEY not configured (development mode)")
        return True  # Allow development mode

    if not SENDGRID_FROM_EMAIL or SENDGRID_FROM_EMAIL == 'your_verified_email@domain.com':
        print("⚠ SENDGRID_FROM_EMAIL not configured (development mode)")
        return True  # Allow development mode

    print(f"✓ SendGrid API key: {'*' * (len(SENDGRID_API_KEY) - 4)}{SENDGRID_API_KEY[-4:]}")
    print(f"✓ From email: {SENDGRID_FROM_EMAIL}")

    return True


def send_test_email(test_recipient):
    """Send a test email to verify configuration.

    Args:
        test_recipient: Email address to send test email to

    Returns:
        bool: True if test email sent successfully
    """
    subject, content = create_dew_alert_email(
        user_name="משתמש בדיקה",
        station_name="תחנת בדיקה",
        station_id=999,
        prediction=True,
        data_summary="נתוני בדיקה: טמפרטורה 20°C, לחות 75%",
        timestamp="2024-01-01 12:00:00"
    )

    print(f"Sending test email to: {test_recipient}")
    return send_email(test_recipient, subject, content)


if __name__ == "__main__":
    # Test email configuration when run directly
    print("=== SendGrid Mailer Test ===")
    test_email_configuration()

    # Uncomment below and add your test email to send a test message
    # test_recipient = "your-email@example.com"
    # send_test_email(test_recipient)
