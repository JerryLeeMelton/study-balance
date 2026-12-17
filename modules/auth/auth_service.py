"""Student accounts: creating them, checking logins and reading profiles.

Passwords are never saved. The database only keeps a scrambled version (a "hash"), which can be
used to check a password but can't be turned back into one.
"""
import re
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from database.connection import query

hasher = PasswordHasher()

# Used when someone logs in with an email that has no account, so the check takes just as long.
# Otherwise, a faster answer would reveal which emails have accounts.
DUMMY_HASH = hasher.hash('not-a-real-account-password')

def validate_profile(first, last, email, hours, zone):
    """Check the details on the Registration and Profile forms. Returns them ready to save."""
    first, last, email, zone = first.strip(), last.strip(), email.strip().lower(), zone.strip()
    if not first or not last or max(len(first), len(last)) > 50:
        raise ValueError('Enter first and last names (1–50 characters).')
    if len(email) > 255 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid email address.')
    # Study hours per day: 0.1 to 24, with no more than one decimal place.
    try:
        hours = Decimal(str(hours))
        if not hours.is_finite() or not Decimal('0.1') <= hours <= 24 or hours != hours.quantize(Decimal('0.1')):
            raise ValueError('Study hours must be 0.1–24, in 0.1-hour increments.')
    except InvalidOperation:
        raise ValueError('Invalid study hours.') from None
    # The time zone has to be a real one, such as America/Chicago.
    try:
        ZoneInfo(zone)
        if len(zone) > 64:
            raise ValueError('Invalid time zone.')
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError('Enter a valid IANA time zone.') from None
    return first, last, email, hours, zone

def register(first, last, email, password, confirmation, hours, zone):
    """Create a new account, if the details and the password are valid."""
    first, last, email, hours, zone = validate_profile(first, last, email, hours, zone)
    if password != confirmation or not 8 <= len(password) <= 128:
        raise ValueError('Passwords must match and contain 8–128 characters.')
    return query('''INSERT INTO users (first_name,last_name,email,password_hash,daily_study_capacity,time_zone,created_at,updated_at)
        VALUES (%s,%s,%s,%s,%s,%s,UTC_TIMESTAMP(),UTC_TIMESTAMP())''',
        (first,last,email,hasher.hash(password),hours,zone), write=True)

def authenticate(email, password):
    """Check a login. Returns the student's ID, or None if the email or password is wrong."""
    if len(password) > 128 or len(email) > 255:
        return None
    rows = query('SELECT user_id,password_hash FROM users WHERE email=%s', (email.strip().lower(),))
    stored = rows[0]['password_hash'] if rows else DUMMY_HASH
    try:
        valid = hasher.verify(stored, password)
    except (VerificationError, InvalidHashError):
        return None
    return rows[0]['user_id'] if rows and valid else None

def get_profile(user_id):
    """The student's name, email, study hours and time zone, or None if there is no account."""
    rows = query('''SELECT user_id,first_name,last_name,email,daily_study_capacity,time_zone
                    FROM users WHERE user_id=%s''', (user_id,))
    return rows[0] if rows else None
