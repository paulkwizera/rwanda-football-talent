# Messaging with guardian safety

**Why:** scouts can find players but can't contact them through the site. Most players are under 18, so an adult must never get a private line to a child without a guardian knowing.

**Design (approved 2026-12-26):** verified scouts and academies can message visible players. For an under-18 player, an admin first calls the guardian and ticks "Guardian agreed" in the admin.

**Rules:**

- Only verified scouts and academies can start a conversation. Players can reply but not start one.
- One conversation per scout and player. It is created with its first message, so there are no empty ones.
- Under-18 conversations show both sides a safety notice. The scout also sees the guardian's name and phone.
- A conversation becomes read-only if the scout loses verification, the guardian's agreement is removed, the player hides their profile, or either account is deactivated.
- Players can't see or set the agreement in their profile form. Changing the guardian's name or phone clears it.
- Players can't change their date of birth once saved, so an under-18 player can't skip the guardian check. Admins can correct it.
- Admins can read conversations but not edit them, and both sides are told so. Deleting stays possible, so accounts can still be removed.

**Approaches:** the guardian agrees first (picked: a parent really is in the loop, at the cost of one call per player), a notice only (no work, weak protection), or no messaging for under-18s (safest, but leaves out most players).

**Not included:** unread counts and badges, trial invites, reporting an account, live chat.
