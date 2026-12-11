import secrets

ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def normalize(raw):
    return "".join(raw.upper().split()).replace("-", "")


def display(code):
    return f"{code[:3]}-{code[3:]}"


def new_code():
    from .models import DivisionCode

    while True:
        value = "".join(secrets.choice(ALPHABET) for _ in range(6))
        if not DivisionCode.objects.filter(value=value).exists():
            return value
