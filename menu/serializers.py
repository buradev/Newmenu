from rest_framework import serializers

from .models import MenuItem, SiteSetting


class SiteSettingSerializer(serializers.ModelSerializer):
    display_name = serializers.ReadOnlyField()
    logo_url = serializers.SerializerMethodField()
    welcome_image_url = serializers.SerializerMethodField()

    class Meta:
        model = SiteSetting
        fields = [
            "custom_restaurant_name",
            "display_name",
            "logo_url",
            "welcome_image_url",
            "updated_at",
        ]

    def get_logo_url(self, obj: SiteSetting) -> str:
        if obj.logo:
            try:
                return obj.logo.url
            except ValueError:
                return ""
        return ""

    def get_welcome_image_url(self, obj: SiteSetting) -> str:
        if obj.welcome_image:
            try:
                return obj.welcome_image.url
            except ValueError:
                return ""
        return ""


class MenuItemSerializer(serializers.ModelSerializer):
    is_unavailable_today = serializers.ReadOnlyField()
    resolved_image_url = serializers.ReadOnlyField()
    category_emoji = serializers.ReadOnlyField()
    category_meta = serializers.SerializerMethodField()
    tags_display = serializers.SerializerMethodField()

    class Meta:
        model = MenuItem
        fields = [
            "id",
            "name",
            "name_amharic",
            "description",
            "description_amharic",
            "price",
            "category",
            "category_emoji",
            "category_meta",
            "tags",
            "tags_display",
            "image",
            "image_url",
            "resolved_image_url",
            "available",
            "unavailable_today_date",
            "is_unavailable_today",
            "is_todays_special",
            "sort_order",
        ]

    def get_category_meta(self, obj: MenuItem) -> dict:
        return obj.CATEGORY_META.get(
            obj.category,
            {"en": obj.get_category_display(), "am": obj.get_category_display(), "emoji": "🍽️"},
        )

    def get_tags_display(self, obj: MenuItem) -> list[dict]:
        return obj.get_tags_display()
