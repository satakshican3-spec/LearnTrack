# LearnTrack

A calm, mobile-friendly study dashboard built with Python and Streamlit.

- Log study sessions by subject, date, and minutes.
- Set a daily goal and watch your weekly activity take shape.
- Earn 100 XP per study hour and a new level every 500 XP.
- Track consecutive study days, subject balance, and recent sessions.
- Explore sample data without replacing your own history.
- Download and restore a CSV backup of your study history.

Study history and preferences live in the current Streamlit session. There is no shared database or account system; download a backup before leaving and restore it on your next visit. A streak stays active if you studied today or yesterday, and ends after a missed day.

## Run locally

```sh
pip install -r requirements.txt
streamlit run app.py
```

## Check the app

```sh
python -m unittest discover -s tests -v
```

Streamlit Community Cloud entry point: `app.py` on the `main` branch.
