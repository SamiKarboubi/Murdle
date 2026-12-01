"""
python manage.py seed_demo

Loads an original demo case, "Last Call on Le Lunaire", so a fresh install
(Docker, CI, a new laptop) has something to play straight away.

The command is idempotent and only touches objects whose slug starts with
"lunaire-", so it never overwrites cases you created in the admin.
Icons are simple hand-written SVGs, stored through the default storage.
"""

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction

from enigmes.models import Enigme, Location, Motive, Suspect, Weapon

PREFIX = "lunaire-"
TITLE = "LAST CALL ON LE LUNAIRE"

INK = "#1d1d1d"


def svg(body):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" '
        f'fill="none" stroke="{INK}" stroke-width="4" stroke-linecap="round" '
        f'stroke-linejoin="round">{body}</svg>'
    )


def portrait(bg, coat, skin, hair):
    return svg(
        '<defs><clipPath id="c"><circle cx="32" cy="32" r="28"/></clipPath></defs>'
        f'<circle cx="32" cy="32" r="28" fill="{bg}"/>'
        f'<g clip-path="url(#c)"><path d="M8 66c2-14 12-22 24-22s22 8 24 22z" fill="{coat}"/></g>'
        f'<circle cx="32" cy="29" r="11" fill="{skin}"/>'
        f"{hair}"
        '<circle cx="32" cy="32" r="28"/>'
    )


# --- icons ---------------------------------------------------------------

ICONS = {
    # Suspects keep their colours in the grid.
    "vermeil": portrait(
        "#e9b8a6", "#5b1a2b", "#f6d7c3",
        '<path d="M20 34c-3-14 4-21 12-21s15 7 12 21c-2-7-6-11-12-11s-10 4-12 11z" fill="#b8361f"/>'
        '<path d="M20 34c0 6 1 10 3 12M44 34c0 6-1 10-3 12" stroke="#b8361f" stroke-width="5"/>',
    ),
    "anis": portrait(
        "#c9d6c1", "#6b5a3e", "#efd2b0",
        '<path d="M20 27c-1-5 1-8 4-9M44 27c1-5-1-8-4-9" stroke="#9a9a9a" stroke-width="5"/>'
        '<circle cx="27" cy="29" r="4" stroke-width="2.5"/><circle cx="37" cy="29" r="4" stroke-width="2.5"/>'
        '<path d="M31 29h2" stroke-width="2.5"/>',
    ),
    "bastien": portrait(
        "#b9c7dd", "#1f2f52", "#f0cfae",
        '<path d="M19 22c2-7 8-10 13-10s11 3 13 10z" fill="#1f2f52"/>'
        '<path d="M17 23h30" stroke-width="5"/>'
        '<path d="M21 26c0 3 1 5 2 6M43 26c0 3-1 5-2 6" stroke="#111" stroke-width="4"/>'
        '<circle cx="32" cy="17" r="2" fill="#e2b740" stroke="none"/>',
    ),
    "oriel": portrait(
        "#d6c6e8", "#4a2a6b", "#ecc9a8",
        '<path d="M19 30c-1-11 5-18 13-18s14 7 13 18" fill="#7b3fa0"/>'
        '<path d="M21 31c-1 6 0 11 2 14M43 31c1 6 0 11-2 14" stroke="#f3f3f3" stroke-width="5"/>'
        '<circle cx="32" cy="17" r="2.5" fill="#e2b740" stroke="none"/>',
    ),
    # Everything else is a monochrome glyph (the grid paints it black).
    "silver-teapot": svg(
        f'<ellipse cx="30" cy="38" rx="15" ry="12" fill="{INK}"/>'
        '<path d="M44 36c7-1 9-5 12-11"/>'
        '<path d="M16 32c-7 0-7 12 0 12"/>'
        f'<rect x="24" y="20" width="12" height="5" rx="2" fill="{INK}"/>'
        f'<circle cx="30" cy="16" r="2.5" fill="{INK}"/>'
        '<path d="M18 54h24"/>'
    ),
    "tarot-deck": svg(
        '<rect x="20" y="9" width="28" height="42" rx="4"/>'
        '<path d="M14 16v40h28"/>'
        f'<path d="M34 19l3 7 7.5 1-5.5 5 1.5 7.5-6.5-3.8-6.5 3.8 1.5-7.5-5.5-5 7.5-1z" fill="{INK}" stroke-width="1.5"/>'
        '<path d="M27 44h14"/>'
    ),
    "coal-shovel": svg(
        '<path d="M48 10L31 33" stroke-width="5"/>'
        '<path d="M42 8l12 9" stroke-width="5"/>'
        f'<path d="M24 28l15 11-7 13c-4 6-14 5-19-1s-3-13 2-15z" fill="{INK}"/>'
    ),
    "ticket-punch": svg(
        '<path d="M16 55l14-21M48 55L34 34" stroke-width="6"/>'
        f'<path d="M23 31c0-12 4-21 9-21s9 9 9 21z" fill="{INK}"/>'
        '<circle cx="32" cy="33" r="3"/>'
        '<path d="M42 16h8M44 10l5-3M44 22l5 3" stroke-width="3"/>'
    ),
    "dining-car": svg(
        '<circle cx="32" cy="34" r="14"/>'
        '<circle cx="32" cy="34" r="7"/>'
        '<path d="M10 14v14M7 14v8c0 3 6 3 6 0v-8M10 28v24"/>'
        '<path d="M54 14c-5 3-5 14 0 16v22"/>'
    ),
    "sleeper-cabin": svg(
        '<path d="M8 18v34M56 36v16M8 44h48M8 36h48v8"/>'
        f'<rect x="12" y="28" width="12" height="7" rx="3" fill="{INK}"/>'
        '<path d="M42 10a8 8 0 1 0 8 12 6 6 0 0 1-8-12z"/>'
    ),
    "luggage-van": svg(
        '<rect x="10" y="22" width="44" height="30" rx="5"/>'
        '<path d="M24 22v-6c0-2 2-4 4-4h8c2 0 4 2 4 4v6"/>'
        '<path d="M22 22v30M42 22v30"/>'
        f'<circle cx="18" cy="56" r="2" fill="{INK}"/><circle cx="46" cy="56" r="2" fill="{INK}"/>'
    ),
    "train-roof": svg(
        '<rect x="8" y="34" width="44" height="14" rx="3"/>'
        '<path d="M52 41h6M6 54h52"/>'
        f'<circle cx="18" cy="50" r="3" fill="{INK}"/><circle cx="42" cy="50" r="3" fill="{INK}"/>'
        '<path d="M14 40h6M26 40h6M38 40h6" stroke-width="3"/>'
        f'<path d="M34 8a10 10 0 1 0 12 15 8 8 0 0 1-12-15z" fill="{INK}"/>'
    ),
    "inheritance": svg(
        '<path d="M16 12h28c4 0 6 2 6 6v34H22c-4 0-6-2-6-6z"/>'
        '<path d="M24 22h18M24 30h18M24 38h10"/>'
        f'<circle cx="42" cy="44" r="6" fill="{INK}"/>'
        '<path d="M39 50l-2 7M45 50l2 7" stroke-width="3"/>'
    ),
    "hide-secret": svg(
        '<path d="M21 28v-7a11 11 0 0 1 22 0v7"/>'
        f'<path fill-rule="evenodd" d="M14 28h36v26H14z M32 36a4 4 0 0 0-2 7.5V48h4v-4.5A4 4 0 0 0 32 36z" fill="{INK}"/>'
    ),
    "jealousy": svg(
        f'<path d="M31 54L12 34C4 26 9 12 20 12c5 0 9 3 11 7l-4 9 6 6-4 8 4 7z" fill="{INK}"/>'
        f'<path d="M35 54l3-7-4-8 6-6-4-9c2-4 6-12 12-12 10 0 15 14 7 22z" fill="{INK}"/>'
    ),
    "prophecy": svg(
        '<circle cx="32" cy="28" r="17"/>'
        '<path d="M20 52h24M24 45l-4 7M40 45l4 7"/>'
        f'<path d="M27 21l2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="{INK}" stroke-width="1.5"/>'
        '<path d="M38 32a7 7 0 0 1-5 6" stroke-width="3"/>'
    ),
}


# --- content -------------------------------------------------------------

SUSPECTS = [
    dict(slug="vermeil", name="Countess Vermeil",
         description="Travels with eleven trunks and a grudge against her late husband's will.",
         height="5'7\"", handedness="LEFT-HANDED", eye_color="GREEN EYES",
         hair_color="RED HAIR", sign="SCORPIO"),
    dict(slug="anis", name="Professor Anis",
         description="The world's leading expert on railway timetables. Has never once been on time.",
         height="6'1\"", handedness="RIGHT-HANDED", eye_color="BROWN EYES",
         hair_color="GREY HAIR", sign="CAPRICORN"),
    dict(slug="bastien", name="Conductor Bastien",
         description="Has punched forty thousand tickets and smiled at exactly none of their owners.",
         height="5'10\"", handedness="RIGHT-HANDED", eye_color="BLUE EYES",
         hair_color="BLACK HAIR", sign="LEO"),
    dict(slug="oriel", name="Madame Oriel",
         description="A fortune teller who swears she foresaw this trip. She also foresaw sunshine.",
         height="5'4\"", handedness="LEFT-HANDED", eye_color="GREY EYES",
         hair_color="WHITE HAIR", sign="PISCES"),
]

LOCATIONS = [
    dict(slug="dining-car", name="THE DINING CAR", indoor="INDOOR",
         description="White tablecloths, silver cutlery, and a soup that is somehow boiling and cold."),
    dict(slug="sleeper-cabin", name="THE SLEEPER CABIN", indoor="INDOOR",
         description="Two bunks, one tiny sink, and a window full of moonlit mountains."),
    dict(slug="luggage-van", name="THE LUGGAGE VAN", indoor="INDOOR",
         description="A maze of trunks, hatboxes and one suspiciously heavy cello case."),
    dict(slug="train-roof", name="THE ROOF OF THE TRAIN", indoor="OUTDOOR",
         description="Freezing, windy, and the best view in Europe. Mind the tunnels."),
]

WEAPONS = [
    dict(slug="silver-teapot", name="A SILVER TEAPOT", weight="MEDIUM-WEIGHT", material="MADE OF SILVER",
         description="Engraved with the Ferrand family crest. Still warm."),
    dict(slug="tarot-deck", name="A DECK OF TAROT CARDS", weight="LIGHT-WEIGHT", material="MADE OF PAPER",
         description="The edges are suspiciously sharp, and the Death card is missing."),
    dict(slug="coal-shovel", name="A COAL SHOVEL", weight="HEAVY-WEIGHT", material="MADE OF IRON",
         description="Borrowed from the locomotive. Still covered in soot."),
    dict(slug="ticket-punch", name="A TICKET PUNCH", weight="LIGHT-WEIGHT", material="MADE OF STEEL",
         description="Makes a perfect little hole in anything. Anything."),
]

MOTIVES = [
    dict(slug="inheritance", name="TO SECURE AN INHERITANCE", description=""),
    dict(slug="hide-secret", name="TO HIDE A SECRET", description=""),
    dict(slug="jealousy", name="OUT OF JEALOUSY", description=""),
    dict(slug="prophecy", name="TO FULFILL A PROPHECY", description=""),
]


def s(slug):
    return PREFIX + slug


ENIGME = dict(
    title=TITLE,
    story=(
        "The night train Le Lunaire was halfway across the Alps when its owner, the railway baron "
        "Octave Ferrand, failed to show up for his midnight cognac. The train will not stop before "
        "dawn. That leaves four passengers, four hours, and one detective who really just wanted "
        "to sleep."
    ),
    suspects=[s("vermeil"), s("anis"), s("bastien"), s("oriel")],
    locations=[s("dining-car"), s("sleeper-cabin"), s("luggage-van"), s("train-roof")],
    weapons=[s("silver-teapot"), s("tarot-deck"), s("coal-shovel"), s("ticket-punch")],
    motives=[s("inheritance"), s("hide-secret"), s("jealousy"), s("prophecy")],
    clues_and_evidence=[
        "Whoever brought the coal shovel had black hair.",
        "The person who wanted to fulfill a prophecy was left-handed.",
        "A passenger with green eyes was seen sending back a cold soup in the dining car.",
        "The ticket punch never left the inside of the train.",
        "A Pisces was shuffling a deck of tarot cards and humming.",
        "Whoever acted out of jealousy was out in the cold, under the stars.",
        "The body of Octave Ferrand was found among the suitcases in the luggage van.",
    ],
    statements=[
        {"speaker": "Countess Vermeil", "text": "Professor Anis was in the luggage van. I saw him go in."},
        {"speaker": "Professor Anis", "text": "Countess Vermeil brought the ticket punch. I'd bet my tenure on it."},
        {"speaker": "Conductor Bastien", "text": "Whoever carried the silver teapot was after an inheritance."},
        {"speaker": "Madame Oriel", "text": "The cards told me to stay in my sleeper cabin, so I did."},
    ],
    solution={
        "murder_id": 2,
        "story": "Professor Anis killed Octave Ferrand in the luggage van with a ticket punch, to hide a secret.",
        "description": (
            "Ferrand had discovered that the Professor's celebrated history of European railways "
            "was copied, word for word, from a 1931 timetable. One punch, one hole, one less reader. "
            "He nearly got away with it, but a man who swears he never set foot in the luggage van "
            "should not walk around with a luggage tag stuck to his shoe."
        ),
        "cases": [
            {"id": 1, "suspect": s("vermeil"), "weapon": s("silver-teapot"),
             "location": s("dining-car"), "motive": s("inheritance")},
            {"id": 2, "suspect": s("anis"), "weapon": s("ticket-punch"),
             "location": s("luggage-van"), "motive": s("hide-secret")},
            {"id": 3, "suspect": s("bastien"), "weapon": s("coal-shovel"),
             "location": s("train-roof"), "motive": s("jealousy")},
            {"id": 4, "suspect": s("oriel"), "weapon": s("tarot-deck"),
             "location": s("sleeper-cabin"), "motive": s("prophecy")},
        ],
    },
)


class Command(BaseCommand):
    help = "Load the original demo case 'Last Call on Le Lunaire' (idempotent)."

    @transaction.atomic
    def handle(self, *args, **options):
        for model, rows, folder in (
            (Suspect, SUSPECTS, "suspects"),
            (Location, LOCATIONS, "locations"),
            (Weapon, WEAPONS, "weapons"),
            (Motive, MOTIVES, "motives"),
        ):
            for row in rows:
                row = dict(row)
                slug = row.pop("slug")
                obj, _ = model.objects.update_or_create(slug=s(slug), defaults=row)
                if not obj.icon:
                    obj.icon.save(f"{s(slug)}.svg", ContentFile(ICONS[slug].encode()), save=True)

        defaults = dict(ENIGME)
        title = defaults.pop("title")
        _, created = Enigme.objects.update_or_create(title=title, defaults=defaults)
        verb = "Created" if created else "Updated"
        self.stdout.write(self.style.SUCCESS(f"{verb} demo case: {title}"))
