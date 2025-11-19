# app/services/email_service.py
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from core.config import (
    EMAIL_HOST,
    EMAIL_PORT,
    EMAIL_USERNAME,
    EMAIL_PASSWORD,
    EMAIL_SENDER,
    EMAIL_USE_TLS,
)

def send_invite_email(to_email: str, token: str, test_link: str, candidate_name: str):
    """
    Sends an invitation email to the candidate with the test token and link.
    """
    if not all([EMAIL_HOST, EMAIL_PORT, EMAIL_USERNAME, EMAIL_PASSWORD]):
        print("Email configuration is not set. Skipping email sending.")
        return False

    message = MIMEMultipart("alternative")
    message["Subject"] = "Your Skill Verification Test Invitation"
    message["From"] = EMAIL_SENDER
    message["To"] = to_email

    # Create the plain-text and HTML version of your message
    text = f"""
    Hi {candidate_name},

    You have been invited to take a skill verification test.
    
    Your token is: {token}
    You can access the test directly at: {test_link}

    Good luck!
    """

    html = f"""
    <html>
      <body>
        <h2>Hi {candidate_name},</h2>
        <p>You have been invited to take a skill verification test.</p>
        <p>Your token is: <strong>{token}</strong></p>
        <p>You can access the test directly by clicking the link below:</p>
        <a href="{test_link}">{test_link}</a>
        <br>
        <p>Good luck!</p>
      </body>
    </html>
    """

    # Turn these into plain/html MIMEText objects
    part1 = MIMEText(text, "plain")
    part2 = MIMEText(html, "html")

    # Add HTML/plain-text parts to MIMEMultipart message
    # The email client will try to render the last part first
    message.attach(part1)
    message.attach(part2)

    try:
        server = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        if EMAIL_USE_TLS:
            server.starttls()
        server.login(EMAIL_USERNAME, EMAIL_PASSWORD)
        server.sendmail(EMAIL_SENDER, to_email, message.as_string())
        server.quit()
        print(f"Successfully sent email to {to_email}")
        return True
    except Exception as e:
        print(f"Error sending email: {e}")
        return False
