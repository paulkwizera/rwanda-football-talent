# ⚽ Impano Football

A talent platform for young footballers in Rwanda.

- **Players** register and add their basics: age, height, weight, nationality, position, preferred foot, district and the pitch where they train. They can upload a **profile picture** and a **cover picture**, which are resized automatically (and stripped of GPS location data) so pages stay fast on mobile data.
- **Scouts and academies** search players by position, age range, height, district, foot and more, and sort the results by newest, youngest or tallest. Then they visit the player's pitch to watch them train.
- **Highlight videos:** players add up to 5 YouTube clips (goals, saves, skills). Each clip shows as a thumbnail, and the YouTube player only loads when someone taps it, which saves mobile data. Scouts can filter for players who have videos.
- **Shortlist:** scouts and academies save players they like to a private list, with a private note on each one. Players who hide their profile also drop out of it.
- **Profile views:** players see how many scouts and academies viewed their profile in the last 7 days, but not who.
- **Messages:** verified scouts and academies can message players, who can reply. Unread messages are counted in the top bar. Players under 18 can only be messaged after an admin has called their guardian and the guardian agreed.
- **Trial invitations:** verified scouts and academies invite players to a trial with a date and venue, and players accept or decline. For players under 18, the trial is only confirmed after an admin has called their guardian about it.
- **Reports:** players can report a scout or academy from a conversation or a trial invitation. Admins see the number of open reports in the top bar and review each one. The scout is not told.
- **Admin stats:** admins see how many players there are per position, age group and district at `/stats/`.
- **Coming next:** training trackers (speed, distance). See [ROADMAP.md](ROADMAP.md).

> "Impano" is a working name. Rename it whenever you like.

## Tech stack

- Python 3.10+ and Django 5.2
- Server-rendered HTML templates and plain CSS (no heavy frameworks, so pages load fast on mobile data)
- SQLite for development

## Getting started

```bash
# 1. Clone and enter the project
git clone https://github.com/<your-username>/rwanda-football-talent.git
cd rwanda-football-talent

# 2. Create a virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create the database
python manage.py makemigrations accounts players scouting videos messaging trials reports
python manage.py migrate

# 5. Create an admin account (to verify scouts)
python manage.py createsuperuser

# 6. Run it
python manage.py runserver
```

Open http://127.0.0.1:8000.

To fill the site with 50 sample players for testing the search:

```bash
python manage.py seed_players
# more players, or start fresh:
python manage.py seed_players --count 200 --clear
```

Sample players' usernames start with `demo_` and they share the password `demo-pass-123`.

Run the tests with:

```bash
python manage.py test
```

## How it works

| Who | Can do |
|---|---|
| Player | Sign up, fill in their football profile, hide or show it from searches |
| Scout / Academy | Sign up, add their organisation, search and filter players, view profiles |
| Verified Scout / Academy | Everything above, plus see contact details, message players and invite them to trials |
| Admin | Verify scouts and academies at `/admin/` (tick **Is verified**), record guardians' agreement, see player numbers at `/stats/` |

### Protecting young players

Most players on the platform will be under 18, so a few rules are built in from the start:

- Players under 18 must add a parent or guardian name and phone number.
- For under-18 players, scouts see the **guardian's** contact, not the player's.
- Contact details are shown only to scouts and academies an admin has verified.
- Scouts can't message an under-18 player until an admin has called the guardian and ticked **Guardian agreed to messages** on the player in `/admin/`. Changing the guardian's name or phone clears the tick.
- A trial with an under-18 player is only confirmed after an admin has called the guardian and ticked **Guardian agreed to this trial**. In `/admin/`, open **Trial invites** and filter by **Needs a call** to see who to phone.
- Players can't change their date of birth after saving it, so they can't skip these rules. An admin can correct it in `/admin/`.
- Every under-18 conversation shows a safety notice, and admins can read all conversations.
- Players can report a scout or academy. In `/admin/`, open **Account reports**: unhandled ones come first, with links to the conversation or trial and to the scout's **Is verified** tick. A report changes nothing until an admin acts on it.
- Players can hide their profile from searches at any time.
- Only the training pitch is shown, never a home address.

## Project structure

```
config/      settings, main URLs, home page view
accounts/    custom User model with roles (player, scout, academy), sign up and log in
players/     player profile model, form and pages
scouting/    scout/academy profile and the player search
messaging/   conversations between scouts and players
trials/      trial invitations and answers
reports/     players' reports about scouts, for admins to review
templates/   HTML templates
static/css/  styles
```

## Daily workflow

```bash
git pull
# ... make your change for the day (see ROADMAP.md) ...
python manage.py test
git add .
git commit -m "Short description of what you did"
git push
```
