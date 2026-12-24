# Profile views

**Why:** players build a profile but never learn whether anyone looked. A weekly count gives them a reason to come back and improve it.

**Design (approved 2026-12-24):** the player's dashboard says how many scouts and academies viewed their profile in the last 7 days. With no views, it suggests adding a photo or video.

**Rules:** only scouts and academies count, once each per week. Players see the number, never who looked.

**Approaches:** one record per scout and player with the latest visit date (picked: small, and counts correctly), a record of every visit (allows history charts but grows quickly), or a plain counter (can't tell scouts apart or count by week).

**Also:** tests use a fast password hasher, because the normal one is slow on purpose. Real accounts are unchanged.
