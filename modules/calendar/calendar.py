import calendar
import re
import streamlit as st
from mysql.connector import Error
from modules.auth.session import require_user, logout
from modules.auth.auth_service import get_profile
from modules.calendar.calendar_service import local_today,urgency,courses,events,upcoming

def render():
    uid = require_user()
    st.header('Calendar')
    try:
        profile = get_profile(uid)
        if not profile: logout()
        today = local_today(profile['time_zone'])
        opts = {None:'All courses'}  # Course IDs are keys, not names.
        opts.update({c['course_id']:c['course_name'] for c in courses(uid)})
        c1,c2,c3 = st.columns(3)
        year = c1.number_input('Year', 1900, 2200, today.year)
        month = c2.selectbox('Month', range(1,13), index=today.month-1, format_func=lambda m:calendar.month_name[m])
        course = c3.selectbox('Course', list(opts), format_func=opts.get)
        rows = events(uid,year,month,course)
        by_day = {}
        for row in rows: by_day.setdefault(row['due_date'].day,[]).append(row)
        st.caption('Course color • red = overdue • select a deadline to see details')
        for col,name in zip(st.columns(7), ['Mon','Tue','Wed','Thu','Fri','Sat','Sun']): col.markdown('**'+name+'**')
        selected_key = 'calendar_selected'
        for week in calendar.Calendar().monthdayscalendar(year,month):
            for col,day in zip(st.columns(7),week):
                if not day: continue
                with col:
                    st.markdown(f'**{day}**')
                    for row in by_day.get(day,[]):
                        overdue = urgency(row['due_date'],row['status'],today)=='Overdue'
                        color = row['color'] or '#64748b'
                        if not re.fullmatch(r'#[0-9a-fA-F]{6}',color): color='#64748b'
                        st.markdown(f'<span style="color:{color}">●</span>',unsafe_allow_html=True)
                        if st.button(('🔴 ' if overdue else '')+row['title'],key=f"event_{row['assignment_id']}"):
                            st.session_state[selected_key]=row['assignment_id']
        future = upcoming(uid,today,course)
        st.subheader('Upcoming deadlines')
        if not future: st.info('No upcoming deadlines.')
        else:
            for row in future:
                if st.button(f"{row['due_date']} | {row['title']} ({row['course_name']})",key=f"future_{row['assignment_id']}"):
                    st.session_state[selected_key]=row['assignment_id']
        # Only display a selected assignment if it occurs in the current user's queried rows.
        chosen = next((r for r in rows+future if r['assignment_id']==st.session_state.get(selected_key)),None)
        if chosen:
            st.subheader('Assignment details')
            for label,key in [('Title','title'),('Course','course_name'),('Type','assignment_type'),('Due date','due_date'),('Status','status'),('Priority','priority'),('Estimated hours','estimated_hours'),('Description','description'),('Notes','notes')]:
                st.text(f'{label}: {chosen[key] if chosen[key] is not None else "—"}')
            st.text('Urgency: '+urgency(chosen['due_date'],chosen['status'],today))
    except Error:
        st.error('Could not load calendar data.')
