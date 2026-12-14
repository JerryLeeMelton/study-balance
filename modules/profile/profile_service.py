from database.connection import query
from modules.auth.auth_service import validate_profile

def update_profile(user_id, first,last,email,hours,zone):
    values = validate_profile(first,last,email,hours,zone)
    query('''UPDATE users SET first_name=%s,last_name=%s,email=%s,daily_study_capacity=%s,time_zone=%s,
        updated_at=UTC_TIMESTAMP() WHERE user_id=%s''', (*values,user_id), write=True)
