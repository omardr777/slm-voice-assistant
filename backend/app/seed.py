"""Convenience script: creates a fixed demo user (with default accounts/cards
provisioned automatically) for manual testing and the live demo. Running it
again makes the demo debit card active, so the demo can be rehearsed many times.

Usage: python -m app.seed
"""

from . import models
from .database import Base, SessionLocal, engine
from .provisioning import create_user_with_defaults

DEMO_EMAIL = "demo@bankco.io"
DEMO_PASSWORD = "demo1234"
DEMO_DEBIT_CARD = "7410"  # the card in the film, the slides and the live demo


def _restore_demo_card(db, user: models.User) -> None:
    card = next((c for c in user.cards if c.type == "debit" and c.last_four == DEMO_DEBIT_CARD), None)
    if card is None:  # database created before the demo card had a fixed number
        card = models.Card(user_id=user.id, type="debit", last_four=DEMO_DEBIT_CARD)
        db.add(card)
    card.status = "active"


def seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        existing = db.query(models.User).filter(models.User.email == DEMO_EMAIL).first()
        if existing:
            _restore_demo_card(db, existing)
            db.commit()
            print(f"Demo user already exists: {DEMO_EMAIL}")
            return

        create_user_with_defaults(db, DEMO_EMAIL, DEMO_PASSWORD, card_numbers={"debit": DEMO_DEBIT_CARD})
        db.commit()
        print(f"Created demo user: {DEMO_EMAIL} / {DEMO_PASSWORD}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
