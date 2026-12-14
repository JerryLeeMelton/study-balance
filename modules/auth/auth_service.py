import re
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from database.connection import query

hasher = PasswordHasher()
DUMMY_HASH = hasher.hash('not-a-real-account-password')

def validate_profile(first, last, email, hours, zone):
    first, last, email, zone = first.strip(), last.strip(), email.strip().lower(), zone.strip()
    if not first or not last or max(len(first), len(last)) > 50:
        raise ValueError('Enter first and last names (1–50 characters).')
    if len(email) > 255 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email):
        raise ValueError('Enter a valid email address.')
    try:
        hours = Decimal(str(hours))
        if not hours.is_finite() or not Decimal('0.1') <= hours <= 24 or hours != hours.quantize(Decimal('0.1')):
            raise ValueError('Study hours must be 0.1–24, in 0.1-hour increments.')
    except InvalidOperation:
        raise ValueError('Invalid study hours.') from None
    try:
        ZoneInfo(zone)
        if len(zone) > 64:
            raise ValueError('Invalid time zone.')
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError('Enter a valid IANA time zone.') from None
    return first, last, email, hours, zone

def register(first, last, email, password, confirmation, hours, zone):
    first, last, email, hours, zone = validate_profile(first, last, email, hours, zone)
    if password != confirmation or not 8 <= len(password) <= 128:
        raise ValueError('Passwords must match and contain 8–128 characters.')
    return query('''INSERT INTO users (first_name,last_name,email,password_hash,daily_study_capacity,time_zone,created_at,updated_at)
        VALUES (%s,%s,%s,%s,%s,%s,UTC_TIMESTAMP(),UTC_TIMESTAMP())''',
        (first,last,email,hasher.hash(password),hours,zone), write=True)

def authenticate(email, password):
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
    rows = query('''SELECT user_id,first_name,last_name,email,daily_study_capacity,time_zone
                    FROM users WHERE user_id=%s''', (user_id,))
    return rows[0] if rows else None
