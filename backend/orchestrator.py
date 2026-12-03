"""M1 · 3.1/5.1. Fixture path makes UI/API integration possible before models train."""
from backend.schemas import MessageIn, MessageOut
from backend.state_machine import LOCKED

def handle_message(session: dict, message: MessageIn) -> MessageOut:
    if session['state'] in LOCKED:
        raise ValueError('Session is locked')
    # TODO(M1): call slot checker, extraction and M4 router; validate every candidate.
    # Never commit a feature/structural change until the user confirms its impact.
    # Do not present this fixture as trained inference or actual message processing.
    return MessageOut(id=session['id'], state=session['state'].value,
                      spec=session['versions'][-1], reply='Fixture only: message processing is not implemented.',
                      route='fixture', mode='fixture')
