from django.utils.html import format_html
from django.contrib import admin
from .models import (
    Vehicle,
    VehicleNode,
    MaintenancePrediction,
    MaintenanceAction
)

# ======================================================
# 🚜 1. ТЕХНИКА (главная таблица)
# ======================================================

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    """
    Основная таблица автопарка строительной техники
    """

    list_display = (
        "name",
        "vehicle_type",
        "inventory_number",
        "status",
        "mileage_km",
        "open_site_link",  # ✅ ссылка
    )

    def open_site_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank">🔗 Открыть</a>',
            obj.get_absolute_url()
        )

    open_site_link.short_description = "Карточка на сайте"

    list_filter = ("vehicle_type", "status")
    search_fields = ("name", "inventory_number", "model")

    ordering = ("name",)

    fieldsets = (
        ("Основные данные", {
            "fields": ("name", "vehicle_type", "model", "inventory_number")
        }),
        ("Эксплуатация", {
            "fields": ("mileage_km", "engine_hours", "status")
        }),
        ("ТО", {
            "fields": ("last_service_date",)
        }),
    )


# ======================================================
# ⚙ 2. УЗЛЫ ТЕХНИКИ
# ======================================================

@admin.register(VehicleNode)
class VehicleNodeAdmin(admin.ModelAdmin):
    """
    Узлы и агрегаты конкретной машины
    """

    list_display = (
        "name",
        "vehicle",
        "current_wear_percent",
        "last_replacement_date"
    )

    list_filter = ("name",)
    search_fields = ("name", "vehicle__name")

    ordering = ("vehicle", "name")


# ======================================================
# 🔮 3. ПРОГНОЗЫ ТО И ЗАМЕН
# ======================================================

@admin.register(MaintenancePrediction)
class MaintenancePredictionAdmin(admin.ModelAdmin):
    """
    Прогнозируемые события ТО-1, ТО-2 и замены узлов
    """

    list_display = (
        "vehicle",
        "event_type",
        "predicted_date",
        "urgency",
        "status",
        "open_site_link",
    )

    def open_site_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank">🔗 Детали</a>',
            obj.get_absolute_url()
        )

    open_site_link.short_description = "Прогноз на сайте"

    list_filter = ("event_type", "urgency", "status")
    search_fields = ("vehicle__name", "description", "reason")

    ordering = ("predicted_date",)

    fieldsets = (
        ("Основное", {
            "fields": ("vehicle", "event_type", "node")
        }),
        ("Прогноз", {
            "fields": ("description", "predicted_date", "urgency", "reason")
        }),
        ("Статус", {
            "fields": ("status",)
        }),
    )


# ======================================================
# 📝 4. ДЕЙСТВИЯ ИНЖЕНЕРОВ
# ======================================================

@admin.register(MaintenanceAction)
class MaintenanceActionAdmin(admin.ModelAdmin):
    """
    Действия персонала по прогнозам (закрытие, заказ запчастей)
    """

    llist_display = (
        "prediction",
        "action_type",
        "action_date",
        "open_site_link",
    )

    def open_site_link(self, obj):
        return format_html(
            '<a href="{}" target="_blank">🔗 Перейти</a>',
            obj.get_absolute_url()
        )

    open_site_link.short_description = "Прогноз на сайте"

    list_filter = ("action_type",)
    search_fields = ("prediction__vehicle__name", "comment")

    ordering = ("-action_date",)
