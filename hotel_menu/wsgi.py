"""
WSGI config for hotel_menu project.
"""
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "hotel_menu.settings")

application = get_wsgi_application()
