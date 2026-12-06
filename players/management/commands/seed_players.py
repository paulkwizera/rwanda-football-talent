"""
Create sample players so you can test the scout search.

    python manage.py seed_players              # 50 players
    python manage.py seed_players --count 200
    python manage.py seed_players --clear      # delete old sample players first

Every sample player's username starts with "demo_" and they all share the
password printed at the end, so you can also log in as one of them.
"""
import random
from datetime import date, timedelta

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction

from accounts.models import User
from players.choices import FEET, POSITIONS
from players.models import PlayerProfile

DEMO_PREFIX = "demo_"
DEMO_PASSWORD = "demo-pass-123"

MALE_NAMES = [
    "Jean", "Eric", "Patrick", "Emmanuel", "Olivier", "Kevin", "Didier",
    "Fabrice", "Innocent", "Yves", "Thierry", "Samuel", "David", "Moses",
]
FEMALE_NAMES = [
    "Aline", "Diane", "Grace", "Clarisse", "Josiane", "Ange", "Sandrine",
    "Divine", "Esther", "Ritha",
]
SURNAMES = [
    "Mugisha", "Niyonzima", "Habimana", "Uwimana", "Nshimiyimana", "Hakizimana",
    "Mukamana", "Iradukunda", "Ishimwe", "Byiringiro", "Manzi", "Ndayishimiye",
    "Tuyisenge", "Uwase", "Kayitesi", "Niyomugabo",
]
# (district, pitch) pairs, so the pitch always matches the district.
PITCHES = [
    ("nyarugenge", "Kimisagara pitch"),
    ("nyarugenge", "Nyamirambo stadium"),
    ("kicukiro", "Kicukiro sector ground"),
    ("gasabo", "Kinyinya pitch"),
    ("gasabo", "Remera school ground"),
    ("huye", "Huye stadium"),
    ("musanze", "Ubworoherane stadium"),
    ("rubavu", "Umuganda stadium"),
    ("rusizi", "Rusizi stadium"),
    ("nyagatare", "Nyagatare stadium"),
    ("muhanga", "Muhanga stadium"),
    ("rwamagana", "Rwamagana pitch"),
    ("bugesera", "Nyamata ground"),
    ("karongi", "Karongi lakeside pitch"),
]
TRAINING_DAYS = ["Mon, Wed, Fri from 4pm", "Tue, Thu from 5pm", "Sat & Sun mornings", "Every weekday after school"]
TEAMS = ["", "", "School team", "Sector team", "Local academy", "District U17", "District U20"]


class Command(BaseCommand):
    help = "Create sample players for testing the scout search."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=50, help="How many players to create (default 50)")
        parser.add_argument("--clear", action="store_true", help="Delete existing sample players first")
        parser.add_argument("--seed", type=int, default=None, help="Random seed, for the same data every time")

    @transaction.atomic
    def handle(self, *args, **options):
        rng = random.Random(options["seed"])

        if options["clear"]:
            demo_users = User.objects.filter(username__startswith=DEMO_PREFIX)
            removed = demo_users.count()
            demo_users.delete()
            self.stdout.write(f"Deleted {removed} old sample players.")

        password = make_password(DEMO_PASSWORD)  # hash once, it's slow
        number = User.objects.filter(username__startswith=DEMO_PREFIX).count()
        created = 0

        while created < options["count"]:
            number += 1
            username = f"{DEMO_PREFIX}{number:03d}"
            if User.objects.filter(username=username).exists():
                continue
            self.create_player(rng, username, password)
            created += 1

        self.stdout.write(self.style.SUCCESS(
            f"Created {created} sample players. Log in as any of them, "
            f"e.g. '{DEMO_PREFIX}001', with the password '{DEMO_PASSWORD}'."
        ))

    def create_player(self, rng, username, password):
        gender = rng.choice(["male", "male", "male", "female"])
        first_name = rng.choice(MALE_NAMES if gender == "male" else FEMALE_NAMES)
        last_name = rng.choice(SURNAMES)

        age = rng.randint(12, 23)
        dob = date.today() - timedelta(days=age * 365 + rng.randint(30, 330))

        position = rng.choice(POSITIONS)[0]
        secondary = ""
        if rng.random() < 0.4:
            secondary = rng.choice([p for p, _ in POSITIONS if p != position])

        height = rng.randint(148, 172) if age < 15 else rng.randint(160, 190)
        if position == "GK":
            height += 6
        weight = max(35, height - 105 + rng.randint(-6, 8))

        district, pitch = rng.choice(PITCHES)

        user = User.objects.create(
            username=username,
            password=password,
            first_name=first_name,
            last_name=last_name,
            role=User.Role.PLAYER,
            phone=f"078{rng.randint(1000000, 9999999)}",
        )
        is_minor = age < 18
        PlayerProfile.objects.create(
            user=user,
            date_of_birth=dob,
            gender=gender,
            nationality="Rwandan",
            district=district,
            position=position,
            secondary_position=secondary,
            preferred_foot=rng.choice(FEET)[0],
            height_cm=height,
            weight_kg=weight,
            current_team=rng.choice(TEAMS),
            training_pitch=pitch,
            training_days=rng.choice(TRAINING_DAYS),
            bio="Sample player created for testing.",
            guardian_name=f"{rng.choice(MALE_NAMES + FEMALE_NAMES)} {last_name}" if is_minor else "",
            guardian_phone=f"073{rng.randint(1000000, 9999999)}" if is_minor else "",
            open_to_trials=rng.random() < 0.8,
        )
