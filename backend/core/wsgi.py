"""
WSGI config for core project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

application = get_wsgi_application()

# Automatically apply any pending database migrations on server boot/reload
try:
    from django.core.management import call_command
    call_command('migrate', interactive=False)
except Exception as _e:
    import logging
    logging.getLogger('django').warning(f"Auto-migrate on WSGI startup: {_e}")
