"""The CSS for the Calendar page.

Streamlit has no options for these details, so they are set with CSS. Each rule starts with
".st-key-", which Streamlit adds to anything on the page that has a key. That way the rules only
change the calendar.
"""

# The month and week grid.
GRID = '''
.st-key-calendar_grid [data-testid="stVerticalBlock"] { gap: 0.45rem; }
.st-key-calendar_grid [data-testid="stHorizontalBlock"] { gap: 0.25rem; }
.st-key-calendar_grid [class*="st-key-cal_today_"] { outline: 2px solid #4F46E5; border-radius: 8px; }
.st-key-calendar_grid [class*="st-key-cal_busy_"] { background: rgba(245,158,11,.07); border-radius: 8px; }
.st-key-calendar_grid [class*="st-key-cal_weekend_"] { background: #F8FAFC; border-radius: 8px; }
.st-key-calendar_grid .cal-weekday { text-align: center; background: #F8FAFC; padding: 5px; border-radius: 5px; font-weight: 600; color: #475569; }
.st-key-calendar_grid .cal-date { display: flex; align-items: center; justify-content: space-between; gap: 4px; font-size: .85rem; font-weight: 600; min-height: 26px; line-height: 1.5; padding-bottom: 4px; box-sizing: border-box; }
.st-key-calendar_grid .cal-date-today { background: #4F46E5; color: white; border-radius: 20px; padding: 3px 7px; }
.st-key-calendar_grid .cal-busy-count { background: #FEF3C7; color: #92400E; padding: 2px 6px; border-radius: 12px; font-size: .72rem; white-space: nowrap; }
'''

# The pop-up date picker and the arrow buttons.
PICKER = '''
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
'''

# The list of upcoming deadlines.
UPCOMING = '''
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
.st-key-calendar_upcoming button > div { justify-content: flex-start; }
'''


def event_style(key, color):
    """One assignment in the grid, in its course's color.

    The two characters after each {color}, such as 12 or 55, make the color lighter.
    """
    return f'''
.st-key-{key} button {{
    background-color: {color}12;
    border: 1px solid {color}55;
    border-left: 4px solid {color};
    border-radius: 6px;
    min-height: 32px;
    padding: 3px 6px;
    justify-content: flex-start !important;
}}
.st-key-{key} button:hover {{ border-color: {color}; }}
.st-key-{key} button [data-testid="stMarkdownContainer"] {{
    min-width: 0; width: 100%; overflow: hidden; flex: 1;
}}
.st-key-{key} button p {{
    font-size: 0.82rem;
    font-weight: 500;
    width: 100%;
    text-align: left !important;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
}}
'''


def upcoming_style(key, color):
    """One assignment in the upcoming list, in its course's color."""
    return f'''
.st-key-{key} button {{
    background-color: {color}0D;
    border: 1px solid {color}44;
    border-left: 4px solid {color};
}}
.st-key-{key} button:hover {{ background-color: {color}1A; border-color: {color}; }}
'''
