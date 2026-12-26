# Roadmap: one small commit a day

Each day is a task you can finish in 30 to 90 minutes. Tick it off when it's done (editing this file counts as part of that day's commit).
If a day's task feels too big, split it over two days. That's two commits.

## Week 1: Get it running and polish the basics

- [x] **Day 1:** Set up locally (see README), run `makemigrations`, and commit the migration files.
  `git commit -m "Add initial migrations"`
- [ ] **Day 2:** Create a few test players and a scout through the site. Fix anything that looks off. Add screenshots to the README.
- [x] **Day 3:** Add a "Profile completeness" bar on the player's profile (photo, bio, training days filled in).
- [x] **Day 4:** Add a `seed_players` management command that creates 50 fake players for testing search.
- [x] **Day 5:** Add sorting to search results (newest, youngest, tallest).
- [x] **Day 6:** Show the scout's organisation and a "Verified" badge in the top bar.
- [x] **Day 7:** Add a custom 404 and 403 page that match the site style.

## Week 2: Player videos

- [x] **Day 8:** Create a `videos` app with a `PlayerVideo` model (player, title, YouTube link, created date).
- [x] **Day 9:** Let players add and delete video links from their profile.
- [x] **Day 10:** Show the videos on the profile page as embedded YouTube players.
- [x] **Day 11:** Validate links (only YouTube for now) and limit players to 5 videos.
- [x] **Day 12:** Add a "Has videos" filter to the scout search.
- [ ] **Day 13:** Allow direct video upload (file field, size limit, mp4 only).
- [ ] **Day 14:** Write tests for the videos app.

## Week 3: Messaging and trial invitations

- [x] **Day 15:** Create a `messaging` app with `Conversation` and `Message` models.
- [x] **Day 16:** Let verified scouts start a conversation from a player's profile.
- [ ] **Day 17:** Build an inbox page listing conversations, newest first, with unread counts. (The page is done; unread counts are left.)
- [x] **Day 18:** Build the conversation page (read and reply).
- [x] **Day 19:** For under-18 players, show the guardian's phone in every conversation and add a safety notice.
- [ ] **Day 20:** Create a `TrialInvite` model (scout, player, date, venue, status: pending, accepted, declined).
- [ ] **Day 21:** Let scouts send trial invites, and players accept or decline them.
- [ ] **Day 22:** Show an unread messages and invites badge in the top bar.
- [ ] **Day 23:** Add a "Report this account" button that flags a scout for admin review.
- [ ] **Day 24:** Write tests for messaging and invites.

## Week 4: Scout tools and analytics

- [x] **Day 25:** Let scouts save players to a shortlist.
- [x] **Day 26:** Add notes on shortlisted players that only the scout can see.
- [x] **Day 27:** Record profile views and show players "X scouts viewed your profile this week".
- [x] **Day 28:** Create a simple stats page for admins: players per district, per position, per age.
- [ ] **Day 29:** Add charts to the stats page.
- [ ] **Day 30:** Add a "Scout visit" log: the date a scout went to watch a player at their pitch.

## Week 5 and later: Training trackers

- [ ] **Day 31:** Create a `training` app with a `TrainingSession` model (player, date, duration, notes).
- [ ] **Day 32:** Let players log sprint times (e.g. 30 m and 100 m) after each session.
- [ ] **Day 33:** Show a progress chart of a player's sprint times on their profile.
- [ ] **Day 34:** Add a "Fastest 30 m" filter and leaderboard for scouts.
- [ ] **Day 35:** Research GPS trackers and phone sensors for measuring speed in training. Write notes in `docs/trackers.md`.

## Also good for a quick day

- Improve the wording on a page
- Add a test for an untested view
- Translate a page into Kinyarwanda (Django i18n)
- Make one page look better on a small phone screen
- Deploy to a free host (PythonAnywhere, Render) and add the link to the README
