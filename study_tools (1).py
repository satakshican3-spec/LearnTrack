"""Focus timer and active recall from pasted notes."""
import re
from datetime import datetime
from time import monotonic
from zoneinfo import ZoneInfo

import streamlit as st

from study_data import SUBJECTS


def make_questions(notes):
    """Turn definitions and factual sentences into recall prompts."""
    cards = []
    for line in notes.splitlines():
        line = re.sub(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)", "", line).strip()
        definition = re.fullmatch(r"([^:]{2,65}):\s*(.+)", line)
        if definition and len(definition[2].split()) >= 2:
            cards.append((f"What do your notes say about {definition[1].strip()}?", definition[2]))
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line):
            words = list(re.finditer(r"\b[A-Za-z][A-Za-z'-]{4,}\b", sentence))
            candidates = [word for word in words if word.group().lower() not in {
                "about", "after", "before", "because", "their", "there", "these",
                "those", "which", "while", "would", "should", "could", "through",
                "between", "during", "other", "another",
            }]
            if len(sentence.split()) >= 5 and candidates:
                word = max(candidates, key=lambda match: len(match.group()))
                masked = re.sub(rf"(?<!\w){re.escape(word.group())}(?!\w)", "____", sentence, flags=re.I)
                cards.append((f"Fill in the blank: {masked}", word.group()))
    return list(dict.fromkeys(cards))[:12]


def focus_timer():
    st.header("Focus timer")
    state = st.session_state
    if "focus_timer" not in state:
        state.focus_timer = {"remaining": 0, "deadline": None, "duration": 0}

    @st.fragment(run_every=1)
    def display_timer():
        timer = state.focus_timer
        deadline = timer["deadline"]
        if deadline is not None and deadline <= monotonic():
            timer.update(deadline=None, remaining=0, completed=True)
        running = timer["deadline"] is not None
        active = running or timer["remaining"] > 0
        minutes = st.number_input("Focus minutes", min_value=1, max_value=120, value=25, disabled=active)
        subject = st.selectbox("Subject", SUBJECTS, key="focus_subject", disabled=active)
        remaining = max(0, int(timer["deadline"] - monotonic() + .999)) if running else timer["remaining"]
        shown = remaining if active or timer.get("completed") else minutes * 60
        st.metric("Time left", f"{shown // 60:02d}:{shown % 60:02d}")
        if active:
            st.progress(min(1.0, 1 - remaining / timer["duration"]))
        first, second = st.columns(2)
        if running and first.button("Pause"):
            timer.update(deadline=None, remaining=max(1, remaining))
            st.rerun()
        if not running and first.button("Resume" if active else "Start focus timer", type="primary"):
            if not active:
                timer.update(duration=minutes * 60, remaining=minutes * 60, subject=subject, completed=False)
            timer["deadline"] = monotonic() + timer["remaining"]
            st.rerun()
        if (active or timer.get("completed")) and second.button("Reset timer"):
            timer.update(deadline=None, remaining=0, completed=False)
            st.rerun()
        if timer.get("completed"):
            st.success("Focus session complete!")
            if st.button("Log this session"):
                today = datetime.now(ZoneInfo(state.timezone)).date()
                state.logs.append({"Date": today.isoformat(), "Subject": timer["subject"], "Hours": timer["duration"] / 3600})
                timer["completed"] = False
                st.rerun()
        st.caption("Keep this tab open during your session.")

    display_timer()


def notes_quiz():
    st.header("Notes and practice")
    state = st.session_state
    st.caption("Paste your own notes. Try full sentences or lines like ‘Photosynthesis: Plants use light to make sugar.’ Notes and quizzes stay in this app session.")
    if "study_notes_text" not in state:
        state.study_notes_text = state.get("saved_study_notes", "")
    with st.form("study_notes"):
        notes = st.text_area("Study notes", height=200, max_chars=15000, key="study_notes_text")
        if st.form_submit_button("Make practice questions", type="primary"):
            state.saved_study_notes = notes
            state.quiz_cards = make_questions(notes)
            state.quiz_index = 0
            state.quiz_revealed = False
            state.quiz_recalled = 0
            if not state.quiz_cards:
                st.warning("Add a few complete sentences or definitions so there’s enough material for questions.")
    cards = state.get("quiz_cards", [])
    if not cards:
        return
    index = state.quiz_index
    if index == len(cards):
        st.success(f"Practice complete. You recalled {state.quiz_recalled} of {len(cards)} answers.")
        if st.button("Practise again"):
            state.update(quiz_index=0, quiz_recalled=0, quiz_revealed=False)
            st.rerun()
        return
    st.progress(index / len(cards), text=f"Question {index + 1} of {len(cards)}")
    prompt, answer = cards[index]
    st.text(prompt)
    if not state.quiz_revealed:
        with st.form("answer_form", clear_on_submit=True):
            response = st.text_input("Your answer")
            if st.form_submit_button("Reveal answer"):
                if response.strip():
                    state.quiz_revealed = True
                    state.quiz_response = response.strip()
                    st.rerun()
                st.info("Try an answer before revealing it.")
    else:
        st.text(f"Your answer: {state.quiz_response}")
        st.text(f"From your notes: {answer}")
        for column, label, recalled in zip(st.columns(2), ["I got it", "Needs practice"], [1, 0]):
            if column.button(label):
                state.quiz_recalled += recalled
                state.quiz_index += 1
                state.quiz_revealed = False
                st.rerun()
