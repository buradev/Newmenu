from django import forms
from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.utils.html import format_html

from .models import MenuItem, SiteSetting


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    fields = (
        "custom_restaurant_name",
        "logo",
        "logo_preview",
        "welcome_image",
        "welcome_image_preview",
        "updated_at",
    )
    readonly_fields = ("logo_preview", "welcome_image_preview", "updated_at")

    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False

    def changelist_view(self, request, extra_context=None):
        obj = SiteSetting.get_solo()
        url = reverse("admin:menu_sitesetting_change", args=[obj.pk])
        return HttpResponseRedirect(url)

    @admin.display(description="Current Logo Preview")
    def logo_preview(self, obj: SiteSetting):
        if obj and obj.logo:
            try:
                return format_html(
                    '<div style="padding:8px;background:#0f0f1a;display:inline-block;border-radius:12px;border:1px solid #d4a574;">'
                    '<img src="{}" alt="Restaurant Logo" style="width:72px;height:72px;object-fit:cover;border-radius:50%;display:block;" />'
                    "</div>",
                    obj.logo.url,
                )
            except ValueError:
                pass
        return format_html(
            '<span style="color:#888;">No logo uploaded (falling back to default icon).</span>'
        )

    @admin.display(description="Current Welcome Splash Preview")
    def welcome_image_preview(self, obj: SiteSetting):
        if obj and obj.welcome_image:
            try:
                return format_html(
                    '<div style="padding:8px;background:#0f0f1a;display:inline-block;border-radius:12px;border:1px solid #d4a574;">'
                    '<img src="{}" alt="Welcome Splash" style="max-width:220px;max-height:320px;object-fit:cover;border-radius:8px;display:block;" />'
                    "</div>",
                    obj.welcome_image.url,
                )
            except ValueError:
                pass
        return format_html(
            '<span style="color:#888;">No welcome splash image configured (menu opens immediately).</span>'
        )


class MenuItemAdminForm(forms.ModelForm):
    class Meta:
        model = MenuItem
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["tags"].help_text = (
            'JSON list of dietary tags, e.g. ["vegan", "gluten_free"]. '
            'Supported tags: "vegan", "non_fasting", "gluten_free", "chef_special".'
        )


@admin.register(MenuItem)
class MenuItemAdmin(admin.ModelAdmin):
    form = MenuItemAdminForm
    list_display = (
        "thumbnail_preview",
        "name",
        "name_amharic",
        "category",
        "price_etb",
        "available",
        "is_todays_special",
        "unavailable_today_badge",
        "sort_order",
    )
    list_display_links = ("thumbnail_preview", "name")
    list_filter = (
        "category",
        "available",
        "is_todays_special",
        "unavailable_today_date",
    )
    search_fields = ("name", "name_amharic", "description", "description_amharic")
    list_editable = ("available", "sort_order")
    ordering = ("sort_order", "id")
    readonly_fields = ("image_preview", "created_at", "updated_at")
    fieldsets = (
        (
            "Bilingual Dish Details",
            {
                "fields": (
                    ("name", "name_amharic"),
                    "description",
                    "description_amharic",
                    ("category", "price"),
                    "tags",
                )
            },
        ),
        (
            "Photography",
            {
                "fields": (
                    "image",
                    "image_url",
                    "image_preview",
                )
            },
        ),
        (
            "Availability & Curation",
            {
                "fields": (
                    ("available", "is_todays_special"),
                    "unavailable_today_date",
                    "sort_order",
                )
            },
        ),
        (
            "Timestamps",
            {
                "classes": ("collapse",),
                "fields": ("created_at", "updated_at"),
            },
        ),
    )

    @admin.display(description="Photo")
    def thumbnail_preview(self, obj: MenuItem):
        url = obj.resolved_image_url
        if url:
            return format_html(
                '<img src="{}" alt="{}" style="width:44px;height:44px;object-fit:cover;border-radius:8px;border:1px solid #d4a574;" />',
                url,
                obj.name,
            )
        return format_html(
            '<span style="display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:8px;background:#1a1a2e;font-size:20px;">{}</span>',
            obj.category_emoji,
        )

    @admin.display(description="Photo Preview")
    def image_preview(self, obj: MenuItem):
        url = obj.resolved_image_url
        if url:
            return format_html(
                '<img src="{}" alt="{}" style="max-width:240px;max-height:180px;object-fit:cover;border-radius:10px;border:1px solid #d4a574;" />',
                url,
                obj.name,
            )
        return format_html(
            '<span style="color:#888;">No image set (category emoji {} will be shown).</span>',
            obj.category_emoji,
        )

    @admin.display(description="Price (ETB)", ordering="price")
    def price_etb(self, obj: MenuItem) -> str:
        return f"{obj.price:,.2f} ETB"

    @admin.display(description="Unavailable Today", boolean=True)
    def unavailable_today_badge(self, obj: MenuItem) -> bool:
        return obj.is_unavailable_today
