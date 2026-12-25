# Admin stats page

**Why:** whoever runs the site needs to see where players are signing up and where they are missing.

**Design (approved 2026-12-25):** a "Stats" page at `/stats/` with the total, visible and hidden player counts, then players by position, by age group and by district (with province totals).

**Rules:** staff accounts only, linked from the top bar. Hidden players are counted, but no names are shown. Zeros stay visible, because the gaps are the useful part. Positions count a player's main position only. Ages use the academy dashboard's groups, plus an "Other ages" row when someone falls outside them, so totals add up.

**Approaches:** a page in the site's own style (picked: matches the design, simple), a page inside Django admin (needs customised admin templates and looks different), or an analytics package (too heavy for three tables).

**Not included:** charts, which are Day 29.
