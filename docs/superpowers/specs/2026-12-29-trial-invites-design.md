# Trial invitations with guardian safety

**Why:** a scout and a player can chat, but there is no clear record of when and where a trial is, or who agreed to it. A trial means a child meeting an adult in person, so a guardian's agreement to messages is not enough.

**Design (approved 2026-12-29):** verified scouts and academies invite a player to a trial with a date, time, venue and optional note. The player accepts or declines on a "Trials" page. For an under-18 player, the trial is only confirmed after an admin calls the guardian and ticks "Guardian agreed to this trial" in the admin.

**Rules:**

- Only verified scouts and academies can invite, and only players who can be messaged and are open to trials.
- One waiting invite per scout and player.
- Until the trial starts, the player can accept or decline, and can still pull out after accepting. The scout can cancel.
- Details can't be edited. To change them, the scout cancels and sends a new invite, so the player and guardian always agree to the real date and venue.
- An invite goes on hold, and can't be accepted, if the scout loses verification, the guardian's agreement to messages is removed, the player hides their profile, or either account is deactivated.
- Changing the guardian's name or phone clears the agreement on upcoming trials.
- The top bar counts invites waiting for the player's answer, separate from unread messages.
- Admins can read every invite but change only the guardian tick.

**Approaches:** a separate `trials` app that reuses the messaging safety rules (picked), adding it to `messaging` (less setup, but mixes two features), or invites as special chat messages (dates and answers are hard to track).

**Not included:** SMS or email alerts, editing an invite, reporting an account, trial results.
