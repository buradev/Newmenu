import io
from functools import wraps

import qrcode
from django.contrib.auth import authenticate, login, logout
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MenuItem, SiteSetting
from .serializers import MenuItemSerializer, SiteSettingSerializer


def staff_required(view_func):
    """Redirect unauthenticated or non-staff users to the staff login page."""

    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            login_url = f"/staff/login/?next={request.get_full_path()}"
            return redirect(login_url)
        return view_func(request, *args, **kwargs)

    return _wrapped


def customer_menu_view(request):
    site_setting = SiteSetting.get_solo()
    active_items = MenuItem.objects.filter(available=True).order_by("sort_order", "id")
    specials = [item for item in active_items if item.is_todays_special][: MenuItem.MAX_TODAYS_SPECIALS]

    context = {
        "site_setting": site_setting,
        "site_setting_data": SiteSettingSerializer(site_setting).data,
        "menu_items_data": MenuItemSerializer(active_items, many=True).data,
        "specials_data": MenuItemSerializer(specials, many=True).data,
        "categories": [
            {"key": "all", "en": "All", "am": "ሁሉም", "emoji": "✨"},
            *[
                {"key": key, **meta}
                for key, meta in MenuItem.CATEGORY_META.items()
            ],
        ],
        "dietary_tags": [
            {"key": key, **meta}
            for key, meta in MenuItem.TAG_META.items()
        ],
    }
    return render(request, "menu/customer_menu.html", context)


def staff_login_view(request):
    next_url = request.GET.get("next") or request.POST.get("next") or "/staff/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/staff/"

    if request.user.is_authenticated and request.user.is_staff:
        return redirect(next_url)

    error = None
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is None:
            error = "Invalid username or password. / የተሳሳተ የተጠቃሚ ስም ወይም የይለፍ ቃል።"
        elif not user.is_staff:
            error = "This account does not have staff permissions. / ይህ መለያ የሰራተኛ ፈቃድ የለውም።"
        else:
            login(request, user)
            return redirect(next_url)

    return render(
        request,
        "menu/staff_login.html",
        {
            "site_setting": SiteSetting.get_solo(),
            "next": next_url,
            "error": error,
        },
    )


@require_POST
def staff_logout_view(request):
    logout(request)
    return redirect("staff_login")


@staff_required
def staff_dashboard_view(request):
    site_setting = SiteSetting.get_solo()
    active_items = MenuItem.objects.filter(available=True).order_by("sort_order", "id")
    context = {
        "site_setting": site_setting,
        "menu_items_data": MenuItemSerializer(active_items, many=True).data,
        "max_specials": MenuItem.MAX_TODAYS_SPECIALS,
        "today_date": timezone.localdate().isoformat(),
        "menu_url": request.build_absolute_uri(reverse("customer_menu")),
    }
    return render(request, "menu/staff_dashboard.html", context)


@staff_required
def staff_menu_qr_view(request):
    menu_url = request.build_absolute_uri(reverse("customer_menu"))
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
    )
    qr.add_data(menu_url)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f0f1a", back_color="#ffffff")

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    response = HttpResponse(buf.getvalue(), content_type="image/png")
    if request.GET.get("download") in ("1", "true", "yes"):
        response["Content-Disposition"] = 'attachment; filename="digital-menu-qr.png"'
    return response


class SiteSettingAPIView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        setting = SiteSetting.get_solo()
        return Response(SiteSettingSerializer(setting).data)


class MenuItemViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MenuItemSerializer
    permission_classes = [AllowAny]

    def get_queryset(self):
        qs = MenuItem.objects.filter(available=True).order_by("sort_order", "id")

        category = (self.request.query_params.get("category") or "").strip().lower()
        if category and category != "all":
            qs = qs.filter(category=category)

        specials = (self.request.query_params.get("specials") or "").strip().lower()
        if specials in ("1", "true", "yes"):
            qs = qs.filter(is_todays_special=True)[: MenuItem.MAX_TODAYS_SPECIALS]

        query = (self.request.query_params.get("q") or "").strip()
        if query:
            qs = qs.filter(
                Q(name__icontains=query)
                | Q(name_amharic__icontains=query)
                | Q(description__icontains=query)
                | Q(description_amharic__icontains=query)
            )
        return qs

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        tag_param = (request.query_params.get("tag") or "").strip()
        if tag_param:
            requested_tags = [
                MenuItem.TAG_ALIASES.get(t.strip().lower(), t.strip().lower())
                for t in tag_param.split(",")
                if t.strip()
            ]
            items = [
                item
                for item in queryset
                if all(
                    req in [MenuItem.TAG_ALIASES.get(str(x).lower(), str(x).lower()) for x in (item.tags or [])]
                    for req in requested_tags
                )
            ]
        else:
            items = list(queryset)

        serializer = self.get_serializer(items, many=True)
        return Response(serializer.data)

    @action(
        detail=True,
        methods=["patch"],
        url_path="set-unavailable-today",
        permission_classes=[IsAdminUser],
    )
    def set_unavailable_today(self, request, pk=None):
        item = get_object_or_404(MenuItem, pk=pk)
        today = timezone.localdate()

        if "unavailable" in request.data:
            make_unavailable = bool(request.data["unavailable"])
            item.unavailable_today_date = today if make_unavailable else None
        else:
            item.unavailable_today_date = None if item.is_unavailable_today else today

        item.save(update_fields=["unavailable_today_date", "updated_at"])
        return Response(self.get_serializer(item).data, status=status.HTTP_200_OK)

    @action(
        detail=True,
        methods=["patch"],
        url_path="set-todays-special",
        permission_classes=[IsAdminUser],
    )
    def set_todays_special(self, request, pk=None):
        with transaction.atomic():
            item = get_object_or_404(MenuItem.objects.select_for_update(), pk=pk)

            if "is_todays_special" in request.data:
                target = bool(request.data["is_todays_special"])
            else:
                target = not item.is_todays_special

            if target and not item.is_todays_special:
                if not item.available:
                    return Response(
                        {"detail": "Only active menu items can be featured as Today's Special."},
                        status=status.HTTP_400_BAD_REQUEST,
                    )
                current_specials_count = (
                    MenuItem.objects.filter(is_todays_special=True, available=True)
                    .exclude(pk=item.pk)
                    .count()
                )
                if current_specials_count >= MenuItem.MAX_TODAYS_SPECIALS:
                    return Response(
                        {
                            "detail": (
                                f"Maximum of {MenuItem.MAX_TODAYS_SPECIALS} Today's Specials allowed. "
                                "Remove one before adding another."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST,
                    )

            item.is_todays_special = target
            item.save(update_fields=["is_todays_special", "updated_at"])

        return Response(self.get_serializer(item).data, status=status.HTTP_200_OK)
