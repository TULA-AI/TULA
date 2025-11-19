# app/services/auth_service.py
import os

# In a real application, use a secure comparison and hash passwords
def verify_user(username: str, password: str) -> bool:
    """
    Verifies a user's credentials against environment variables.
    WARNING: This is a basic implementation for demonstration purposes.
    A production system should use a database and hashed passwords.
    """
    hr_username = os.getenv("HR_USERNAME", "admin")
    hr_password = os.getenv("HR_PASSWORD", "admin123")
    
    # Simple string comparison (not secure for production)
    return username == hr_username and password == hr_password
