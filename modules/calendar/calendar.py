import calendar
import inspect
import re
from datetime import date, timedelta

import streamlit as st
from mysql.connector import Error
from modules.auth.session import require_user, logout
from modules.auth.auth_service import get_profile
from modules.calendar.calendar_service import (
    local_today, urgency, courses, events_in_range, upcoming,
    period_bounds, move_period, group_events,
)


def course_color(row):
    color = row.get('color') or '#64748b'
    return color if re.fullmatch(r'#[0-9a-fA-F]{6}', color) else '#64748b'


@st.dialog('Assignment details')
def show_details(row, today):
    st.subheader(row['title'])
    st.caption(f"{row['course_name']} · {row['assignment_type']}")
    left, right = st.columns(2)
    left.markdown(f"**Due date:** {row['due_date']:%b %d, %Y}")
    status = str(row['status'])
    right.markdown(f"**Status:** :green[{status}]" if status == 'Completed' else f"**Status:** {status}")
    priority = str(row['priority'])
    shade = {'High': 'red', 'Medium': 'orange', 'Low': 'green'}.get(priority)
    left.markdown(f'**Priority:** :{shade}[{priority}]' if shade else f'**Priority:** {priority}')
    right.markdown(f"**Estimated hours:** {row['estimated_hours']} hours")
    level = urgency(row['due_date'], row['status'], today)
    shade = {'Completed': 'green', 'Overdue': 'red', 'Critical': 'red', 'Urgent': 'orange'}.get(level)
    st.markdown(f'**Urgency:** :{shade}[{level}]' if shade else f'**Urgency:** {level}')
    st.divider()
    st.markdown('**Description**')
    st.text(row['description'] or '—')
    st.markdown('**Notes**')
    st.text(row['notes'] or '—')
    if st.button('Close', use_container_width=True, key='calendar_close_details'):
        st.rerun()


def event_styles(rows):
    rules = []
    for row in rows:
        aid = int(row['assignment_id'])
        color = course_color(row)
        rules.append(f'''
        .st-key-cal_event_{aid} button {{
            background-color: {color}12;
            border: 1px solid {color}55;
            border-left: 4px solid {color};
            border-radius: 6px;
            min-height: 32px;
            padding: 3px 6px;
            justify-content: flex-start !important;
            text-align: left !important;
        }}
        .st-key-cal_event_{aid} button:hover {{ border-color: {color}; }}
        .st-key-cal_event_{aid} button p {{
            font-size: 0.82rem;
            text-align: left !important;
            width: 100%;
            font-weight: 500;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }}
        .st-key-cal_event_{aid} button [data-testid="stMarkdownContainer"] {{
            min-width: 0; width: 100%; overflow: hidden; flex: 1; text-align: left !important;
        }}
        ''')
    st.markdown('<style>' + ''.join(rules) + '''
        .st-key-calendar_grid [data-testid="stVerticalBlock"] { gap: 0.45rem; }
        .st-key-calendar_grid [data-testid="stHorizontalBlock"] { gap: 0.25rem; }
        .st-key-calendar_grid [class*="st-key-cal_today_"] { outline: 2px solid #4F46E5; border-radius: 8px; }
        .st-key-calendar_grid [class*="st-key-cal_busy_"] { background: rgba(245,158,11,.07); border-radius: 8px; }
        .st-key-calendar_grid [class*="st-key-cal_weekend_"] { background: #F8FAFC; border-radius: 8px; }
        .st-key-calendar_grid .cal-weekday { text-align: center; background: #F8FAFC; padding: 5px; border-radius: 5px; font-weight: 600; color: #475569; }
        .st-key-calendar_grid .cal-date { display: flex; align-items: center; justify-content: space-between; gap: 4px; font-size: .85rem; font-weight: 600; min-height: 26px; line-height: 1.5; padding-bottom: 4px; box-sizing: border-box; }
        .st-key-calendar_grid .cal-date-today { background: #4F46E5; color: white; border-radius: 20px; padding: 3px 7px; }
        .st-key-calendar_grid .cal-busy-count { background: #FEF3C7; color: #92400E; padding: 2px 6px; border-radius: 12px; font-size: .72rem; white-space: nowrap; }
        </style>''', unsafe_allow_html=True)



def navigation_arrow(container, direction, **kwargs):
    """Use Material chevrons when available, with a Unicode fallback."""
    if 'icon' in inspect.signature(st.button).parameters:
        icon = ':material/chevron_left:' if direction < 0 else ':material/chevron_right:'
        return container.button('', icon=icon, **kwargs)
    return container.button('❮' if direction < 0 else '❯', **kwargs)


def picker_styles():
    # Scope the styling to this calendar; other application widgets are untouched.
    st.markdown('''<style>
        [data-testid="stPopoverBody"]:has(.st-key-calendar_mini_picker) {
            width: 330px !important;
            min-width: 0 !important;
            max-width: calc(100vw - 24px) !important;
            padding: 8px !important;
            box-sizing: border-box;
        }
        .st-key-calendar_mini_picker {
            width: 100% !important;
            max-width: 310px;
            margin-inline: auto;
        }
        .st-key-calendar_mini_picker [data-testid="stHorizontalBlock"] {
            gap: 3px !important;
            flex-wrap: nowrap !important;
            align-items: center;
        }
        .st-key-calendar_mini_picker [data-testid="stColumn"] {
            min-width: 0 !important;
        }
        .st-key-calendar_mini_picker [data-testid="stVerticalBlock"],
        .st-key-calendar_mini_picker [data-testid="stVerticalBlockBorderWrapper"],
        .st-key-calendar_mini_picker [data-testid="stLayoutWrapper"] {
            gap: 0px !important;
            row-gap: 0px !important;
        }
        .st-key-calendar_mini_picker [data-testid="stVerticalBlock"] > div {
            margin-block: 0 !important;
        }
        .st-key-calendar_mini_picker [data-testid="stElementContainer"] {
            margin: 0 !important;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_"] {
            min-height: 34px !important;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_week_active_"] {
            background: rgba(79,70,229,.08);
            border-radius: 8px;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_week_"] [data-testid="stHorizontalBlock"] {
            min-height: 34px;
        }
        .st-key-calendar_mini_picker .mini-weekday {
            text-align: center; font-size: .73rem; font-weight: 600;
            opacity: .72; padding: 2px 0;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_"] button {
            width: 32px !important; height: 32px !important;
            min-height: 32px !important; min-width: 0 !important;
            max-width: 100%; padding: 0 !important;
            border: 1px solid transparent !important;
            border-radius: 50% !important;
            background: transparent !important;
            color: inherit !important;
            margin-inline: auto;
            box-shadow: none;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_"] button p {
            font-size: .85rem; line-height: 1; margin: 0;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_"] button:not(:disabled):hover {
            background: rgba(79,70,229,.10) !important;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_"] button:disabled {
            opacity: .42;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_today_"] button {
            border-color: #4F46E5 !important;
        }
        .st-key-calendar_mini_picker [class*="st-key-mini_day_selected_"] button,
        .st-key-calendar_mini_picker [class*="st-key-mini_day_selected_"] button:not(:disabled):hover {
            background: #4F46E5 !important;
            color: white !important;
        }
        .st-key-calendar_mini_picker [data-baseweb="select"] > div {
            min-height: 32px !important;
            font-size: .82rem;
        }
        .st-key-calendar_mini_picker [data-baseweb="select"] [role="combobox"] {
            font-size: .82rem;
        }
        .st-key-calendar_prev button, .st-key-calendar_next button,
        .st-key-mini_nav_prev button, .st-key-mini_nav_next button {
            width: 38px !important; height: 38px !important;
            min-width: 0 !important; min-height: 38px !important;
            max-width: 100%; padding: 0 !important;
            border-radius: 8px !important;
            margin-inline: auto;
        }
        .st-key-mini_nav_prev button, .st-key-mini_nav_next button {
            border-color: transparent !important;
            background: transparent;
        }
        .st-key-calendar_prev button:not(:disabled):hover,
        .st-key-calendar_next button:not(:disabled):hover,
        .st-key-mini_nav_prev button:not(:disabled):hover,
        .st-key-mini_nav_next button:not(:disabled):hover {
            background: rgba(79,70,229,.10) !important;
        }
        .st-key-calendar_prev button p, .st-key-calendar_next button p,
        .st-key-mini_nav_prev button p, .st-key-mini_nav_next button p,
        .st-key-calendar_prev button [data-testid="stIconMaterial"],
        .st-key-calendar_next button [data-testid="stIconMaterial"],
        .st-key-mini_nav_prev button [data-testid="stIconMaterial"],
        .st-key-mini_nav_next button [data-testid="stIconMaterial"] {
            font-size: 24px !important; line-height: 1 !important;
        }
        </style>''', unsafe_allow_html=True)


def render():
    uid = require_user()
    st.markdown('<div style="font-size:1.9rem;font-weight:700;line-height:1.3;margin-bottom:4px">Calendar</div>', unsafe_allow_html=True)
    st.caption('Keep track of assignments and upcoming deadlines.')
    picker_styles()
    try:
        profile = get_profile(uid)
        if not profile:
            logout()
            return
        today = local_today(profile['time_zone'])
        anchor_key = f'calendar_anchor_{uid}'
        if anchor_key not in st.session_state:
            st.session_state[anchor_key] = today
        opts = {None: 'All courses'}
        opts.update({c['course_id']: c['course_name'] for c in courses(uid)})
        nav2, nav1, nav3, heading, mode_col, filter_col = st.columns([0.50, 0.18, 0.18, 1.65, 1.15, 2.8], gap=None)
        view = mode_col.segmented_control('View', ['Month', 'Week'], default='Month',
                                         label_visibility='collapsed', key=f'calendar_mode_{uid}') or 'Month'
        course = filter_col.selectbox('Course', list(opts), format_func=opts.get,
                                     label_visibility='collapsed', key=f'calendar_course_{uid}')
        # Keep navigation within a rolling eleven-year window.
        min_year, max_year = today.year - 5, today.year + 5
        min_date, max_date = date(min_year, 1, 1), date(max_year, 12, 31)
        anchor = max(min_date, min(max_date, st.session_state[anchor_key]))
        previous = move_period(anchor, view, -1)
        following = move_period(anchor, view, 1)
        # A boundary week may overlap the allowed date range.
        can_prev = period_bounds(previous, view)[1] > min_date
        can_next = following <= max_date
        picker_prefix = f'calendar_picker_{uid}'
        open_key = f'{picker_prefix}_open'
        month_key = f'{picker_prefix}_month'
        year_key = f'{picker_prefix}_year'
        tracked_popover = 'on_change' in inspect.signature(st.popover).parameters

        def set_anchor(chosen):
            chosen = max(min_date, min(max_date, chosen))
            st.session_state[anchor_key] = chosen
            st.session_state[month_key] = chosen.month
            st.session_state[year_key] = chosen.year
            if tracked_popover:
                st.session_state[open_key] = False

        # Button callbacks run before the next full render.
        navigation_arrow(nav1, -1, help='Previous period', use_container_width=True,
                    key='calendar_prev', disabled=not can_prev,
                    on_click=set_anchor, args=(previous,))
        nav2.button('Today', use_container_width=True, key='calendar_today',
                    on_click=set_anchor, args=(today,))
        navigation_arrow(nav3, 1, help='Next period', use_container_width=True,
                    key='calendar_next', disabled=not can_next,
                    on_click=set_anchor, args=(following,))

        st.session_state[anchor_key] = anchor
        if month_key not in st.session_state:
            st.session_state[month_key] = anchor.month
        if year_key not in st.session_state:
            st.session_state[year_key] = anchor.year
        start, end = period_bounds(anchor, view)
        if view == 'Month':
            period_label = f'{start:%B %Y}'
        else:
            last = end - timedelta(days=1)
            if start.year == last.year and start.month == last.month:
                period_label = f'{start:%b} {start.day} – {last.day}, {last.year}'
            elif start.year == last.year:
                period_label = f'{start:%b} {start.day} – {last:%b} {last.day}, {last.year}'
            else:
                period_label = f'{start:%b %d, %Y} – {last:%b %d, %Y}'
        def reset_picker_on_open():
            if st.session_state.get(open_key):
                current = st.session_state[anchor_key]
                st.session_state[month_key] = current.month
                st.session_state[year_key] = current.year

        popover_options = {'use_container_width': True}
        # Modern Streamlit permits a fixed trigger width; older versions use the column.
        if 'width' in inspect.signature(st.popover).parameters:
            popover_options = {'width': 250}
        if tracked_popover:
            popover_options.update(key=open_key, on_change=reset_picker_on_open)
        else:
            # Older Streamlit releases cannot close a popover programmatically.
            st.caption('Date picker: click outside to close after selecting a date.')

        with heading.popover(period_label, **popover_options):
            with st.container(key='calendar_mini_picker'):
                pm = st.session_state[month_key]
                py = st.session_state[year_key]

                def move_picker(delta):
                    index = st.session_state[year_key] * 12 + st.session_state[month_key] - 1 + delta
                    year, month0 = divmod(index, 12)
                    if min_year <= year <= max_year:
                        st.session_state[year_key] = year
                        st.session_state[month_key] = month0 + 1

                left, months, years, right = st.columns([1, 3.3, 2.2, 1], gap='small')
                navigation_arrow(left, -1, key='mini_nav_prev', help='Previous month',
                            use_container_width=True, on_click=move_picker, args=(-1,),
                            disabled=(py, pm) == (min_year, 1))
                pm = months.selectbox('Month', range(1, 13),
                                      format_func=lambda m: calendar.month_name[m],
                                      key=month_key, label_visibility='collapsed')
                py = years.selectbox('Year', range(min_year, max_year + 1),
                                     key=year_key, label_visibility='collapsed')
                navigation_arrow(right, 1, key='mini_nav_next', help='Next month',
                             use_container_width=True, on_click=move_picker, args=(1,),
                             disabled=(py, pm) == (max_year, 12))
                for col, name in zip(st.columns(7, gap='small'), ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']):
                    col.markdown(f'<div class="mini-weekday">{name}</div>', unsafe_allow_html=True)
                for mini_week in calendar.Calendar(firstweekday=calendar.MONDAY).monthdatescalendar(py, pm):
                    active = view == 'Week' and start <= mini_week[0] < end
                    week_kind = 'active' if active else 'normal'
                    with st.container(key=f'mini_week_{week_kind}_{uid}_{mini_week[0]:%Y%m%d}'):
                        for col, day in zip(st.columns(7, gap='small'), mini_week):
                            day_kind = 'selected' if day == anchor else 'today' if day == today else 'normal'
                            with col:
                                with st.container(key=f'mini_day_{day_kind}_{uid}_{day:%Y%m%d}'):
                                    st.button(str(day.day), key=f'{picker_prefix}_{day:%Y%m%d}',
                                              help=day.strftime('%A, %B %d, %Y'),
                                              type='primary' if day == anchor else 'secondary',
                                              disabled=day.month != pm or not min_date <= day <= max_date,
                                              use_container_width=True, on_click=set_anchor, args=(day,))
        if view == 'Month':
            weeks = calendar.Calendar(firstweekday=calendar.MONDAY).monthdatescalendar(start.year, start.month)
        else:
            weeks = [[start + timedelta(days=i) for i in range(7)]]
        rows = events_in_range(uid, start, end, course)
        by_day = group_events(rows)
        event_styles(rows)
        # Escape user-supplied names before rendering HTML in the legend.
        from html import escape
        legend = {r['course_name']: course_color(r) for r in rows}
        if legend:
            st.markdown(' &nbsp; '.join(f'<span style="color:{color}">●</span> {escape(str(name))}'
                                      for name, color in legend.items()), unsafe_allow_html=True)
        #st.caption('🔴 Overdue · 🟠 Multiple deadlines · Select an assignment for details')
        selected = None
        with st.container(key='calendar_grid'):
            for col, name in zip(st.columns(7, gap='small'), ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']):
                col.markdown(f'<div class="cal-weekday">{name}</div>', unsafe_allow_html=True)
            for week in weeks:
                max_events = max((len(by_day.get(day, [])) for day in week), default=0)
                height = max(112 if view == 'Month' else 220, 86 + max_events * 44)
                for col, day in zip(st.columns(7, gap='small'), week):
                    day_rows = by_day.get(day, [])
                    kind = 'today' if day == today else 'busy' if len(day_rows) > 1 else 'weekend' if day.weekday() >= 5 else 'day'
                    with col:
                        with st.container(height=height, border=True, key=f'cal_{kind}_{day:%Y%m%d}'):
                            if not start <= day < end:
                                st.caption(str(day.day))
                                continue
                            label = day.strftime('%b %d') if view == 'Week' else str(day.day)
                            date_class = 'cal-date-today' if day == today else ''
                            busy = f'<span class="cal-busy-count">{len(day_rows)} due</span>' if len(day_rows) > 1 else ''
                            st.markdown(f'<div class="cal-date"><span class="{date_class}">{label}</span>{busy}</div>', unsafe_allow_html=True)
                            for row in day_rows:
                                overdue = urgency(row['due_date'], row['status'], today) == 'Overdue'
                                with st.container(key=f"cal_event_{int(row['assignment_id'])}"):
                                    if st.button(('🔴 ' if overdue else '') + row['title'],
                                                 key=f"event_{row['assignment_id']}",
                                                 use_container_width=True,
                                                 help=f"{row['course_name']} · {row['title']}"):
                                        selected = row
        future = upcoming(uid, today, course)
        with st.expander(f'Upcoming deadlines ({len(future)})', expanded=bool(future)):
            if not future:
                st.caption('No upcoming deadlines.')
            else:
                rules = []
                for row in future:
                    aid = int(row['assignment_id'])
                    color = course_color(row)
                    rules.append(f'''
                        .st-key-future_{aid} button {{
                            background-color: {color}0D;
                            border: 1px solid {color}44;
                            border-left: 4px solid {color};
                        }}
                        .st-key-future_{aid} button:hover {{
                            background-color: {color}1A;
                            border-color: {color};
                        }}
                    ''')
                st.markdown('<style>' + ''.join(rules) + '''
                    .st-key-calendar_upcoming [data-testid="stVerticalBlock"] {
                        gap: 5px !important;
                    }
                    .st-key-calendar_upcoming button {
                        min-height: 38px !important;
                        height: auto !important;
                        padding: 5px 10px !important;
                        border-radius: 6px !important;
                        justify-content: flex-start !important;
                        text-align: left !important;
                    }
                    .st-key-calendar_upcoming button [data-testid="stMarkdownContainer"] {
                        flex: 1; min-width: 0; width: 100%;
                        text-align: left !important;
                    }
                    .st-key-calendar_upcoming button p {
                        width: 100%; margin: 0;
                        font-size: .85rem; font-weight: 500;
                        text-align: left !important;
                        white-space: normal; overflow-wrap: anywhere;
                    }
                    </style>''', unsafe_allow_html=True)
                with st.container(key='calendar_upcoming'):
                    for row in future:
                        name = str(row['course_name']).strip()
                        title = str(row['title']).strip()
                        prefix = name + ':'
                        if title.casefold().startswith(prefix.casefold()):
                            title = title[len(prefix):].strip()
                        suffix = f'({name})'
                        if title.casefold().endswith(suffix.casefold()):
                            title = title[:-len(suffix)].strip()
                        due = row['due_date']
                        due_label = f'{due:%b} {due.day}, {due.year}'
                        days = (due - today).days
                        remaining = ('Today' if days == 0 else '1 day' if days == 1
                                     else f'{days} days' if days > 1 else 'Overdue')
                        label = f'{due_label}  ·  {name}  ·  {title}  ·  {remaining}'
                        if st.button(label, key=f"future_{row['assignment_id']}",
                                     use_container_width=True, help=row['title']):
                            selected = row
        st.caption('🔴 Overdue · 🟠 Multiple deadlines · Select an assignment for details')
        if selected is not None:
            show_details(selected, today)
    except Error:
        st.error('Could not load calendar data.')
