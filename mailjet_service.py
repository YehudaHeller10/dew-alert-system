import os
import logging
from mailjet_rest import Client
from datetime import datetime

# Try to load environment variables from mailjet_api_key.env
try:
    from dotenv import load_dotenv

    load_dotenv('mailjet_api_key.env')
except ImportError:
    print("python-dotenv not installed, loading env variables manually")

# Load Mailjet credentials from environment
MAILJET_API_KEY = os.environ.get('API_Key')
MAILJET_SECRET_KEY = os.environ.get('Secret_Key')
MAILJET_FROM_EMAIL = os.environ.get('FROM_EMAIL', 'alonandyehudaproject@gmail.com')
MAILJET_FROM_NAME = os.environ.get('FROM_NAME', 'מערכת חיזוי טל')

# Set up logging
logging.basicConfig(
    filename='mailjet_service.log',
    level=logging.INFO,
    format='%(asctime)s %(levelname)s %(message)s'
)


def send_email(to_email, subject, content, is_html=True):
    """Send an email using Mailjet API.

  Args:
      to_email: Recipient email address (string) or list of addresses
      subject: Email subject line
      content: Email content (text or HTML)
      is_html: True if content is HTML, False for plain text

  Returns:
      bool: True if email sent successfully, False otherwise
  """
    if not MAILJET_API_KEY or not MAILJET_SECRET_KEY:
        logging.warning("Mailjet API credentials not configured - email not sent")
        print(f"Mailjet not configured - would send email to: {to_email}")
        print(f"Subject: {subject}")
        return True  # Return True for development/testing

    # Normalize to_email to list
    if isinstance(to_email, str):
        recipients = [{"Email": to_email.strip()}]
    elif isinstance(to_email, list):
        recipients = [{"Email": email.strip()} for email in to_email]
    else:
        recipients = [{"Email": str(to_email).strip()}]

    # Initialize Mailjet client
    mailjet = Client(auth=(MAILJET_API_KEY, MAILJET_SECRET_KEY), version='v3.1')

    # Prepare email data
    email_data = {
        'Messages': [
            {
                "From": {
                    "Email": MAILJET_FROM_EMAIL,
                    "Name": MAILJET_FROM_NAME
                },
                "To": recipients,
                "Subject": subject,
                "TextPart": content if not is_html else "",
                "HTMLPart": content if is_html else ""
            }
        ]
    }

    try:
        print(f"Sending email via Mailjet to: {', '.join([r['Email'] for r in recipients])}")
        print(f"Subject: {subject}")

        result = mailjet.send.create(data=email_data)

        if result.status_code in (200, 201):
            logging.info(
                f"Email sent successfully via Mailjet to {', '.join([r['Email'] for r in recipients])}: HTTP {result.status_code}")
            print(f"✓ Email sent successfully via Mailjet to {', '.join([r['Email'] for r in recipients])}")
            return True
        else:
            error_msg = f"Mailjet API error {result.status_code}: {result.json()}"
            logging.error(error_msg)
            print(f"✗ Failed to send email: {error_msg}")
            return False

    except Exception as e:
        error_msg = f"Error sending email via Mailjet to {recipients}: {e}"
        logging.error(error_msg)
        print(f"✗ Error: {error_msg}")
        return False


def send_alert_email(subject, html_content, to_email):
    """Legacy function name for backward compatibility with existing code."""
    return send_email(to_email, subject, html_content, is_html=True)


def create_dew_alert_email(user_name, station_name, station_id, prediction, data_summary, timestamp):
    """Create a properly formatted Hebrew dew alert email optimized to avoid spam filters.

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
    # נוסח נושא המייל בצורה שלא תיראה כספאם
    if prediction:
        prediction_text = "צפויה ירידת טל"
        prediction_icon = "💧"
        prediction_color = "#4CAF50"
        # נושא ידידותי ומקצועי שלא ייראה כספאם
        subject = f"עדכון מזג אויר - {station_name}"
    else:
        prediction_text = "לא צפויה ירידת טל"
        prediction_icon = "☀️"
        prediction_color = "#FF9800"
        subject = f"דוח יומי מזג אויר - {station_name}"

    # email content
    html_content = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="he">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>עדכון מזג אויר</title>
    </head>
    <body style="font-family: Arial, sans-serif; direction: rtl; text-align: right; margin: 0; padding: 0; background-color: #f4f4f4;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f4f4f4; padding: 20px 0;">
            <tr>
                <td align="center">
                    <table width="600" cellpadding="0" cellspacing="0" style="background-color: #ffffff; border-radius: 8px; overflow: hidden; box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
                        <!-- Header -->
                        <tr>
                            <td style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px 20px; text-align: center;">
                                <h1 style="margin: 0; font-size: 24px; font-weight: normal;">{prediction_icon} מערכת ניטור מזג אויר</h1>
                            </td>
                        </tr>

                        <!-- Content -->
                        <tr>
                            <td style="padding: 30px 20px;">
                                <p style="font-size: 16px; color: #333; margin: 0 0 20px 0;">שלום {user_name},</p>

                                <p style="font-size: 14px; color: #666; margin: 0 0 20px 0; line-height: 1.6;">
                                    זהו עדכון אוטומטי מהמערכת שלנו לניטור תנאי מזג אויר באזורך.
                                </p>

                                <!-- Prediction Box -->
                                <table width="100%" cellpadding="0" cellspacing="0" style="margin: 20px 0;">
                                    <tr>
                                        <td style="background-color: {prediction_color}; color: white; padding: 20px; border-radius: 6px; text-align: center;">
                                            <p style="margin: 0; font-size: 18px; font-weight: bold;">{prediction_text}</p>
                                        </td>
                                    </tr>
                                </table>

                                <!-- Station Details -->
                                <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f9f9f9; border-radius: 6px; padding: 15px; margin: 20px 0;">
                                    <tr>
                                        <td>
                                            <h3 style="margin: 0 0 10px 0; font-size: 16px; color: #333;">פרטי התחנה:</h3>
                                            <p style="margin: 5px 0; font-size: 14px; color: #666;"><strong>שם התחנה:</strong> {station_name}</p>
                                            <p style="margin: 5px 0; font-size: 14px; color: #666;"><strong>מספר תחנה:</strong> {station_id}</p>
                                        </td>
                                    </tr>
                                </table>

                                <!-- Weather Data -->
                                <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #f9f9f9; border-radius: 6px; padding: 15px; margin: 20px 0;">
                                    <tr>
                                        <td>
                                            <h3 style="margin: 0 0 10px 0; font-size: 16px; color: #333;">נתוני מזג אוויר:</h3>
                                            <p style="margin: 5px 0; font-size: 14px; color: #666; line-height: 1.6;">{data_summary}</p>
                                        </td>
                                    </tr>
                                </table>

                                <p style="font-size: 12px; color: #999; margin: 20px 0 0 0;">
                                    <strong>תאריך ושעה:</strong> {timestamp}
                                </p>
                            </td>
                        </tr>

                        <!-- Footer -->
                        <tr>
                            <td style="background-color: #f0f0f0; padding: 20px; text-align: center;">
                                <p style="margin: 0; font-size: 12px; color: #666; line-height: 1.6;">
                                    הודעה זו נשלחה אוטומטית ממערכת ניטור מזג אויר<br>
                                    המכון להנדסת מערכות חקלאיות וביולוגיות<br>
                                    מרכז וולקני, המועצה לחקלאות
                                </p>
                                <p style="margin: 15px 0 0 0; font-size: 11px; color: #999;">
                                    קיבלת הודעה זו כי נרשמת לקבלת עדכונים מהמערכת שלנו
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """

    return subject, html_content


def test_email_configuration():
    """Test Mailjet email configuration."""
    print("Testing Mailjet email configuration...")

    if not MAILJET_API_KEY:
        print("✗ MAILJET_API_KEY not configured")
        return False

    if not MAILJET_SECRET_KEY:
        print("✗ MAILJET_SECRET_KEY not configured")
        return False

    print(f"✓ Mailjet API key: {'*' * (len(MAILJET_API_KEY) - 4)}{MAILJET_API_KEY[-4:]}")
    print(f"✓ Mailjet Secret key: {'*' * (len(MAILJET_SECRET_KEY) - 4)}{MAILJET_SECRET_KEY[-4:]}")
    print(f"✓ From email: {MAILJET_FROM_EMAIL}")
    print(f"✓ From name: {MAILJET_FROM_NAME}")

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
        data_summary="נתוני בדיקה: טמפרטורה 20°C, לחות 75%, רוח קלה 5 קמ״ש",
        timestamp=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )

    print(f"Sending test email to: {test_recipient}")
    return send_email(test_recipient, subject, content)


if __name__ == "__main__":
    # Test email configuration when run directly
    print("=== Mailjet Service Test ===")
    if test_email_configuration():
        print("\n Mailjet configuration is valid")
        # test_recipient = "email@example.com"
        # send_test_email(test_recipient)
    else:
        print("\n Mailjet configuration is invalid")