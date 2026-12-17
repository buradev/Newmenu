from django.urls import include, path
from rest_framework.routers import DefaultRouter

from .views import (
    MenuItemViewSet,
    SiteSettingAPIView,
    customer_menu_view,
    staff_dashboard_view,
    staff_login_view,
    staff_logout_view,
    staff_menu_qr_view,
)

router = DefaultRouter()
router.register(r"menu", MenuItemViewSet, basename="menu-item")

urlpatterns = [
    path("", customer_menu_view, name="customer_menu"),
    path("staff/", staff_dashboard_view, name="staff_dashboard"),
    path("staff/qr/", staff_menu_qr_view, name="staff_menu_qr"),
    path("staff/login/", staff_login_view, name="staff_login"),
    path("staff/logout/", staff_logout_view, name="staff_logout"),
    path("api/settings/", SiteSettingAPIView.as_view(), name="api_site_settings"),
    path("api/", include(router.urls)),
]
