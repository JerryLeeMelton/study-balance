"""The charts on the Analytics page.

Each function draws one chart on the page. The page loads the data and passes
it in, so these functions never talk to the database.

To swap in a different chart, replace the body of the function and keep its
name and its input. Altair comes with Streamlit, but any chart that Streamlit
can show works here too (for example st.bar_chart, st.pyplot or st.plotly_chart).

Reading the chart code:
    - Each chart is made of layers, such as bars and labels, joined with +.
    - x and y say where things go, and tooltip is what shows when you point at them.
    - After a column name, :Q means it holds numbers and :N means it holds names.
"""
import altair as alt
import pandas as pd
import streamlit as st

# The colors used in the charts.
BLUE = '#257de0'
AMBER = '#f2a600'
GRAY = '#d9dce0'
DARK_GRAY = '#9aa0a6'
DARK_TEXT = '#191919'

# Workload levels from the requirements: (name, from %, to %).
# The chart stops at 150%, so anything higher sits at the right edge.
WORKLOAD_LEVELS = [('Light', 0, 50), ('Normal', 50, 80), ('Heavy', 80, 100), ('Overloaded', 100, 150)]


def hours_label(hours):
    """Format hours for display: 24.0 becomes '24 h' and 15.5 becomes '15.5 h'."""
    return f'{hours:g} h'


def show_workload_level(workload_percent, workload_level):
    """The student's workload as a bar, under a strip of the four workload levels."""
    levels = []
    for name, start, end in WORKLOAD_LEVELS:
        # Each level stops 1% short of the next, which leaves a small gap between them.
        levels.append({'row': 'Workload levels', 'Level': name, 'Range': f'{start}–{end}%',
                       'start': start, 'end': end - 1})

    # The bar stops at 150%, and its label shows the real percentage.
    student = [{'row': 'Your workload', 'start': 0, 'end': min(workload_percent, 150),
                'Workload': f'{workload_percent}%', 'Level': workload_level}]
    bar_color = AMBER if workload_level == 'Overloaded' else BLUE

    # The axis runs a little past 150% to leave room for the label at the end of the bar.
    x_axis = alt.X('start:Q', title='Workload (% of available hours)',
                   scale=alt.Scale(domain=[0, 170], nice=False),
                   axis=alt.Axis(values=[0, 50, 80, 100, 150]))
    y_axis = alt.Y('row:N', title=None, sort=['Workload levels', 'Your workload'])

    # Top row: the four levels and their names. Bottom row: the student's bar and its label.
    level_bars = alt.Chart(pd.DataFrame(levels)).mark_bar(color=GRAY, size=24, cornerRadius=4).encode(
        x=x_axis, x2='end:Q', y=y_axis, tooltip=['Level', 'Range'])
    level_names = alt.Chart(pd.DataFrame(levels)).mark_text(
        align='left', dx=8, fontSize=12, color=DARK_TEXT).encode(x='start:Q', y=y_axis, text='Level:N')
    student_bar = alt.Chart(pd.DataFrame(student)).mark_bar(
        color=bar_color, size=24, cornerRadiusEnd=4).encode(
        x=x_axis, x2='end:Q', y=y_axis, tooltip=['Workload', 'Level'])
    student_label = alt.Chart(pd.DataFrame(student)).mark_text(
        align='left', dx=6, fontSize=12, fontWeight='bold').encode(x='end:Q', y=y_axis, text='Workload:N')

    chart = level_bars + level_names + student_bar + student_label
    st.altair_chart(chart.properties(height=alt.Step(36)))


def show_hours_by_course(courses):
    """Horizontal bars of this week's required hours for each course."""
    data = pd.DataFrame(courses)
    data['label'] = data['required_hours'].map(hours_label)

    bars = alt.Chart(data).mark_bar(color=BLUE, size=18, cornerRadiusEnd=4).encode(
        x=alt.X('required_hours:Q', title='Required study hours',
                axis=alt.Axis(format='d', tickMinStep=1, tickCount=6)),
        y=alt.Y('course_name:N', title=None, sort=None, axis=alt.Axis(labelLimit=250)),
        tooltip=[alt.Tooltip('course_name:N', title='Course'),
                 alt.Tooltip('label:N', title='Required'),
                 alt.Tooltip('open_items:Q', title='Open items')],
    )
    # Write the hours at the end of each bar.
    labels = bars.mark_text(align='left', dx=6, fontSize=12).encode(text='label:N')

    st.altair_chart((bars + labels).properties(height=alt.Step(36)))


def show_status_bar(progress):
    """One bar split into Completed, In progress and Not started assignments."""
    parts = [('Completed', progress['completed_assignments'], BLUE, 'white'),
             ('In progress', progress['in_progress_assignments'], DARK_GRAY, DARK_TEXT),
             ('Not started', progress['not_started_assignments'], GRAY, DARK_TEXT)]

    # Work out where each part starts and ends along the bar. Parts with 0 are left out.
    rows = []
    start = 0
    for status, count, color, text_color in parts:
        if count > 0:
            rows.append({'Status': status, 'Assignments': count, 'start': start,
                         'end': start + count, 'text_color': text_color})
        start += count

    statuses = [part[0] for part in parts]
    colors = [part[2] for part in parts]
    bars = alt.Chart(pd.DataFrame(rows)).mark_bar(height=28, cornerRadius=4).encode(
        x=alt.X('start:Q', axis=None, scale=alt.Scale(domain=[0, start])),
        x2='end:Q',
        color=alt.Color('Status:N', scale=alt.Scale(domain=statuses, range=colors),
                        legend=alt.Legend(title=None, orient='bottom')),
        tooltip=['Status', 'Assignments'],
    )
    # Write the number of assignments inside each part.
    counts = alt.Chart(pd.DataFrame(rows)).mark_text(align='left', dx=8, fontSize=13,
                                                     fontWeight='bold').encode(
        x='start:Q',
        text='Assignments:Q',
        color=alt.Color('text_color:N', scale=None),
    )

    st.altair_chart((bars + counts).properties(height=70))


def show_course_progress(courses):
    """A progress bar for each course, with completed / total and the percentage."""
    data = pd.DataFrame(courses)
    data['course'] = [name + (' (archived)' if status == 'Archived' else '')
                      for name, status in zip(data['course_name'], data['course_status'])]
    data['label'] = [f'{done} / {total} · {percent}%' for done, total, percent in
                     zip(data['completed_assignments'], data['total_assignments'],
                         data['progress_percent'])]
    data['full'] = 100

    # The axis runs past 100% to leave room for the labels on the right.
    x_scale = alt.Scale(domain=[0, 135], nice=False)
    base = alt.Chart(data).encode(
        y=alt.Y('course:N', title=None, sort=None, axis=alt.Axis(labelLimit=250)))
    tooltip = [alt.Tooltip('course:N', title='Course'),
               alt.Tooltip('completed_assignments:Q', title='Completed'),
               alt.Tooltip('total_assignments:Q', title='Total'),
               alt.Tooltip('overdue_assignments:Q', title='Overdue'),
               alt.Tooltip('progress_percent:Q', title='Progress (%)')]

    # A gray bar for the full 100%, a blue bar on top for what's done, and a label at the end.
    track = base.mark_bar(color=GRAY, size=14, cornerRadius=4).encode(
        x=alt.X('full:Q', scale=x_scale, title='Assignments completed (%)',
                axis=alt.Axis(values=[0, 25, 50, 75, 100])),
        tooltip=tooltip,
    )
    progress = base.mark_bar(color=BLUE, size=14, cornerRadius=4).encode(
        x=alt.X('progress_percent:Q', scale=x_scale),
        tooltip=tooltip,
    )
    labels = base.mark_text(align='left', dx=8, fontSize=12).encode(x='full:Q', text='label:N')

    st.altair_chart((track + progress + labels).properties(height=alt.Step(36)))
