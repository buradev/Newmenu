"""
URL configuration for hotel_menu project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Hotel & Restaurant Digital Menu Admin"
admin.site.site_title = "Digital Menu Admin"
admin.site.index_title = "Menu & Branding Management"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", include("menu.urls")),
]

if settings.DEBUG and not settings.USE_CLOUDINARY:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
