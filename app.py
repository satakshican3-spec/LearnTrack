"""LearnTrack's student dashboard. Run with: streamlit run app.py."""

from datetime import datetime, timedelta
from html import escape
from pathlib import Path
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

from study_data import SUBJECTS, build_demo, merge_backup, read_backup, summarise, to_csv, weekly_activity
from study_tools import focus_timer, notes_quiz

st.set_page_config(page_title="LearnTrack · Your study space", page_icon="📚", layout="wide")
st.markdown(f"<style>{Path(__file__).with_name('style.css').read_text()}</style>", unsafe_allow_html=True)

for key, value in {"logs": [], "daily_goal": 60, "demo_mode": False, "timezone": "America/Regina"}.items():
    if key not in st.session_state:
        st.session_state[key] = value

today = datetime.now(ZoneInfo(st.session_state.timezone)).date()
page = st.radio("Study space", ["Dashboard", "Focus timer", "Notes and practice"], horizontal=True, label_visibility="collapsed")
if page == "Focus timer":
    focus_timer()
    st.stop()
if page == "Notes and practice":
    notes_quiz()
    st.stop()
preview = st.session_state.demo_mode
logs = build_demo(today) if preview else st.session_state.logs
stats = summarise(logs, today)
goal = st.session_state.daily_goal
goal_fraction = min(stats["today_minutes"] / goal, 1.0)


def html(content):
    st.markdown(content, unsafe_allow_html=True)


def duration(minutes):
    hours, remainder = divmod(round(minutes), 60)
    if hours and remainder:
        return f"{hours}h {remainder}m"
    return f"{hours}h" if hours else f"{remainder}m"


def toggle_demo():
    st.session_state.demo_mode = not st.session_state.demo_mode


html(f"""
<header class="brand-row">
  <div class="brand"><span class="brand-icon" aria-hidden="true"><svg width="24" height="24" viewBox="0 0 24 24" fill="none"><path d="M12 6C9 3.8 5.5 4 3 5v14c3-1 6-1 9 1 3-2 6-2 9-1V5c-2.5-1-6-1.2-9 1Zm0 0v14" stroke="currentColor" stroke-width="1.7" stroke-linejoin="round"/></svg></span><span>LearnTrack<span class="brand-sub">YOUR STUDY SPACE</span></span></div>
  <span class="date-pill">{today.strftime('%a, %b')} {today.day}</span>
</header>
""")

if preview:
    st.info("You're exploring example data. Your own study history is kept separately.")

hero, daily = st.columns([1.9, 1], gap="large")
with hero:
    html("""
    <section class="hero">
      <span class="eyebrow">A LITTLE EVERY DAY GOES A LONG WAY</span>
      <h1>Small steps.<br><span>Real progress.</span></h1>
      <p>A place to focus, build habits, and see how far you've come.</p>
      <span class="hero-tag"><span class="live-dot"></span> Your next chapter starts today</span>
      <div class="orbit" aria-hidden="true"><div class="orbit-middle"><div class="orbit-core">✦</div></div><span class="orbit-star">✧</span></div>
    </section>
    """)
with daily:
    with st.container(border=True, key="daily-goal"):
        html('<div class="card-kicker">ONE THING AT A TIME</div>')
        st.subheader("Today's little win")
        html(f'<div class="goal-value">{duration(stats["today_minutes"])} <span>/ {duration(goal)}</span></div>')
        st.progress(goal_fraction)
        if goal_fraction >= 1:
            st.caption("Goal complete. Take a moment to enjoy it.")
        else:
            st.caption(f'{duration(max(goal - stats["today_minutes"], 0))} to go. You\'ve got this.')
        html('<span class="goal-footnote">Your time adds up. Every session counts.</span>')

xp_in_level = stats["xp"] % 500
html(f"""
<div class="section-intro"><h2>Your progress, at a glance</h2><p>Good habits are built one session at a time.</p></div>
<div class="stats-grid">
  <article class="stat-card"><span class="stat-icon lavender" aria-hidden="true">↗</span><div class="stat-label">STUDY TIME</div><div class="stat-value">{duration(stats['total_minutes'])}</div><div class="stat-note">All your effort, added up</div></article>
  <article class="stat-card"><span class="stat-icon peach" aria-hidden="true">✦</span><div class="stat-label">TOTAL XP</div><div class="stat-value">{stats['xp']:,}<small> XP</small></div><div class="stat-note">100 XP for every study hour</div></article>
  <article class="stat-card"><span class="stat-icon mint" aria-hidden="true">◷</span><div class="stat-label">CURRENT STREAK</div><div class="stat-value">{stats['streak']}<small> {'day' if stats['streak'] == 1 else 'days'}</small></div><div class="stat-note">{'Keep your streak going today' if stats['streak'] else 'A fresh start is a good start'}</div></article>
  <article class="stat-card"><span class="stat-icon yellow" aria-hidden="true">⚑</span><div class="stat-label">YOUR LEVEL</div><div class="stat-value">{stats['level']:02d}</div><div class="level-track"><span style="width:{xp_in_level / 5}%"></span></div><div class="stat-note">{500 - xp_in_level:,} XP to the next level</div></article>
</div>
""")

if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))

entry, activity = st.columns([1, 1.9], gap="large")
with entry:
    with st.container(border=True, key="session-card"):
        html('<div class="card-kicker">MAKE IT COUNT</div>')
        st.subheader("Log a study session")
        st.caption("Finished studying? Give yourself some credit.")
        with st.form("log_form", clear_on_submit=True, border=False):
            subject = st.selectbox("Subject", SUBJECTS, disabled=preview)
            study_date = st.date_input("Study date", value=today, max_value=today, disabled=preview)
            minutes = st.number_input("Minutes studied", min_value=5, max_value=720, value=30, step=5, disabled=preview)
            submitted = st.form_submit_button("＋  Save my progress", type="primary", width="stretch", disabled=preview)
        if submitted:
            st.session_state.logs.append({"Date": study_date.isoformat(), "Subject": subject, "Hours": minutes / 60})
            st.session_state.notice = f"Saved {minutes} minutes of {subject}. A little further than before."
            st.rerun()
        st.caption("Preview mode is on. Switch back to log your own sessions." if preview else "5 minutes or 2 hours. Showing up is what matters.")

with activity:
    with st.container(border=True, key="activity-card"):
        heading, period = st.columns([1.5, 1])
        with heading:
            html('<div class="card-kicker">FIND YOUR RHYTHM</div>')
            st.subheader("Your study week")
        with period:
            start = today - timedelta(days=6)
            html(f'<div class="period-pill">{start.strftime("%b")} {start.day} – {today.strftime("%b")} {today.day}</div>')
        week = pd.DataFrame(weekly_activity(logs, today))
        chart = alt.Chart(week).mark_bar(cornerRadiusTopLeft=7, cornerRadiusTopRight=7, size=32).encode(
            x=alt.X("Date:O", sort=None, axis=alt.Axis(title=None, labelExpr="timeFormat(toDate(datum.label), '%a')", labelAngle=0, labelPadding=12, domain=False, ticks=False)),
            y=alt.Y("Minutes:Q", scale=alt.Scale(domainMin=0, domainMax=max(goal, int(week['Minutes'].max()) + 15)), axis=alt.Axis(title="Minutes", tickCount=4, domain=False, ticks=False, gridColor="#eeedf4")),
            color=alt.condition(alt.datum.Date == today.isoformat(), alt.value("#705ce7"), alt.value("#d9d2fb")),
            tooltip=[alt.Tooltip("Date:O", title="Date"), alt.Tooltip("Minutes:Q", title="Minutes studied", format=".0f")],
        ).properties(height=230).configure_view(strokeWidth=0).configure_axis(labelColor="#817b92", titleColor="#817b92", labelFontSize=12, titleFontWeight="normal")
        st.altair_chart(chart, width="stretch")
        week_minutes = round(week["Minutes"].sum())
        st.caption(f'{duration(week_minutes)} of progress this week. Keep finding time for you.' if week_minutes else "Your first session will bring this week to life. Start with a few minutes.")

subjects, recent = st.columns([1, 1.9], gap="large")
with subjects:
    with st.container(border=True, key="subjects-card"):
        html('<div class="card-kicker">A LITTLE BALANCE</div>')
        st.subheader("Time by subject")
        if logs:
            grouped = pd.DataFrame(logs).groupby("Subject")["Hours"].sum().sort_values(ascending=False)
            palette = ["#8b76eb", "#f0aa8d", "#80baab", "#e7c777", "#9caddc", "#ce9dcb"]
            for i, (name, hours) in enumerate(grouped.items()):
                share = hours * 60 / stats["total_minutes"] * 100
                html(f'<div class="subject-row"><span>{escape(name)}</span><strong>{duration(hours * 60)}</strong></div><div class="subject-track"><span style="width:{share}%;background:{palette[i % len(palette)]}"></span></div>')
        else:
            html('<div class="empty-subject"><span aria-hidden="true">◎</span><p>A little of this,<br>a little of that.</p><small>See where your study time goes once you log a session.</small></div>')

with recent:
    with st.container(border=True, key="recent-card"):
        html('<div class="card-kicker">LOOK HOW FAR YOU\'VE COME</div>')
        st.subheader("Recent sessions")
        if logs:
            latest = sorted(enumerate(logs), key=lambda item: (item[1]["Date"], item[0]), reverse=True)[:4]
            rows = []
            for _, log in latest:
                session_day = datetime.strptime(log["Date"], "%Y-%m-%d").date()
                day_label = "Today" if session_day == today else session_day.strftime("%b %d")
                rows.append(f'<div class="session-row"><span class="session-dot" aria-hidden="true"></span><strong>{escape(log["Subject"])}</strong><span class="session-date">{day_label}</span><span class="session-duration">{duration(log["Hours"] * 60)}</span><span class="xp-pill">+{round(log["Hours"] * 100)} XP</span></div>')
            html('<div class="sessions">' + ''.join(rows) + '</div>')
            with st.expander("View all study history"):
                history = pd.DataFrame(logs).sort_values("Date", ascending=False).copy()
                history["Minutes"] = (history["Hours"] * 60).round().astype(int)
                st.dataframe(history[["Date", "Subject", "Minutes"]], hide_index=True, width="stretch")
        else:
            html('<div class="empty-recent"><span class="empty-symbol" aria-hidden="true">✧</span><h3>Room for your first win.</h3><p>Log a session, earn some XP, and start<br>building a routine that works for you.</p></div>')

with st.expander("Your goals & study history"):
    preferences, backup = st.columns(2, gap="large")
    with preferences:
        st.subheader("Make it yours")
        st.number_input("Daily study goal (minutes)", min_value=15, max_value=720, step=15, key="daily_goal")
        st.selectbox("Your time zone", ["America/Regina", "America/Edmonton", "America/Vancouver", "America/Winnipeg", "America/Toronto", "America/Halifax", "America/St_Johns", "UTC"], key="timezone")
        st.caption("Goal and time zone changes apply throughout your dashboard.")
    with backup:
        st.subheader("Keep your progress")
        st.caption("Study history is kept for this session. Download a CSV backup before leaving, then restore it on your next visit.")
        st.download_button("Download my study history", to_csv(st.session_state.logs), "learntrack-study-history.csv", "text/csv", disabled=not st.session_state.logs)
        upload = st.file_uploader("Restore a LearnTrack CSV backup", type=["csv"], max_upload_size=2)
        if st.button("Import backup", disabled=upload is None or preview):
            try:
                restored = read_backup(upload.getvalue(), today)
                additions = merge_backup(st.session_state.logs, restored)
                st.session_state.logs.extend(additions)
                st.session_state.notice = f"Imported {len(additions)} sessions from your backup."
                st.rerun()
            except ValueError as error:
                st.error(str(error))

footer, demo = st.columns([1.9, 1])
with footer:
    html('<footer class="footer"><strong>LearnTrack</strong><span>Progress over perfection. Always.</span></footer>')
with demo:
    st.button("← Back to my dashboard" if preview else "Explore with example data →", key="demo-toggle", on_click=toggle_demo, width="stretch")
