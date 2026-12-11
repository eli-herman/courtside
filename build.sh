#!/usr/bin/env bash
set -euo pipefail

python -m pip install --disable-pip-version-check -r requirements.txt
python manage.py collectstatic --no-input
python manage.py migrate --no-input

if [[ "${SEED_DEMO:-0}" == "1" ]]; then
  python manage.py demo
fi

if [[ -n "${DJANGO_SUPERUSER_USERNAME:-}" ]]; then
  python manage.py shell -c '
import os
from django.contrib.auth import get_user_model
from django.core.management import call_command, CommandError

username = os.environ["DJANGO_SUPERUSER_USERNAME"]
account = get_user_model().objects.filter(username=username).first()
if account is None:
    if not os.environ.get("DJANGO_SUPERUSER_PASSWORD"):
        raise CommandError("Set DJANGO_SUPERUSER_PASSWORD for the initial admin.")
    call_command("createsuperuser", interactive=False)
elif not (account.is_active and account.is_superuser and account.is_staff):
    raise CommandError("The configured username is already assigned to another account.")
'
fi
