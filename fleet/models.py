from django.db import models
from django.core.exceptions import ValidationError

# ======================================================
# 1. ТЕХНИКА
# ======================================================

class Vehicle(models.Model):

    VEHICLE_TYPES = [
        ("excavator", "Экскаватор"),
        ("truck", "Самосвал"),
        ("bulldozer", "Бульдозер"),
        ("crane", "Автокран"),
        ("loader", "Погрузчик"),
        ("grader", "Автогрейдер"),
    ]

    # ✅ Только два статуса
    STATUS_CHOICES = [
        ("work", "В работе"),
        ("reserve", "В резерве"),
    ]

    name = models.CharField(max_length=150)

    vehicle_type = models.CharField(
        max_length=30,
        choices=VEHICLE_TYPES
    )

    model = models.CharField(max_length=100)

    inventory_number = models.CharField(
        max_length=50,
        unique=True
    )

    mileage_km = models.PositiveIntegerField(default=0)
    engine_hours = models.PositiveIntegerField(default=0)

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="work"
    )

    # ✅ Последнее ТО
    last_service_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата последнего ТО"
    )

    last_replacement_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата последней замены узла"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.inventory_number})"


    def clean(self):
        allowed_types = [x[0] for x in self.VEHICLE_TYPES]

        if self.vehicle_type not in allowed_types:
            raise ValidationError(
                {"vehicle_type": "Недопустимый тип техники. Выберите из списка."}
            )

    def save(self, *args, **kwargs):
        self.full_clean()  # строгая проверка
        super().save(*args, **kwargs)

    class Meta:
        verbose_name = "Техника"
        verbose_name_plural = "Автопарк"


# ======================================================
# 2. УЗЛЫ И АГРЕГАТЫ
# ======================================================

class VehicleNode(models.Model):

    NODE_TYPES = [
        ("engine", "Двигатель"),
        ("hydraulic", "Гидравлика"),
        ("transmission", "Трансмиссия"),
        ("undercarriage", "Ходовая часть"),
        ("brake", "Тормоза"),
        ("electric", "Электрика"),
    ]

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="nodes"
    )

    name = models.CharField(max_length=100)

    node_type = models.CharField(
        max_length=50,
        choices=NODE_TYPES
    )

    current_wear_percent = models.PositiveSmallIntegerField()
    resource_limit = models.PositiveIntegerField()

    # ✅ Дата последней замены узла (ОСТАЁТСЯ)
    last_replacement_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата последней замены"
    )

    def __str__(self):
        return f"{self.name} — {self.vehicle}"

    class Meta:
        verbose_name = "Узел техники"
        verbose_name_plural = "Узлы техники"


# ======================================================
# 3. ПРОГНОЗ ТО И ЗАМЕН УЗЛОВ
# ======================================================

class MaintenancePrediction(models.Model):

    # ✅ Только 3 события
    EVENT_TYPES = [
        ("to1", "ТО-1"),
        ("to2", "ТО-2"),
        ("replacement", "Замена узла"),
    ]

    URGENCY_LEVELS = [
        ("medium", "Средняя"),
        ("high", "Высокая"),
        ("critical", "Критическая"),
    ]

    STATUS_CHOICES = [
        ("active", "Активно"),
        ("done", "Выполнено"),
    ]

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="predictions"
    )

    # ✅ Узел нужен только для replacement
    node = models.ForeignKey(
        VehicleNode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True
    )

    event_type = models.CharField(
        max_length=30,
        choices=EVENT_TYPES
    )

    description = models.CharField(max_length=255)

    # ✅ Дата прогнозируемого события
    predicted_date = models.DateField()

    urgency = models.CharField(
        max_length=20,
        choices=URGENCY_LEVELS
    )

    reason = models.TextField()

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active"
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.vehicle} — {self.get_event_type_display()}"

    class Meta:
        verbose_name = "Прогноз ТО и замены"
        verbose_name_plural = "Прогнозы ТО и замен"
        ordering = ["predicted_date"]


# ======================================================
# 4. ДЕЙСТВИЯ ПО ПРОГНОЗУ
# ======================================================

class MaintenanceAction(models.Model):
    """
    Управленческие действия персонала по прогнозу
    """

    ACTION_TYPES = [
        ("plan", "Запланировать"),
        ("order_parts", "Заказать запчасти"),
        ("monitor", "Мониторинг"),
        ("close", "Закрыть прогноз"),
    ]

    prediction = models.ForeignKey(
        MaintenancePrediction,
        on_delete=models.CASCADE,
        related_name="actions",
        verbose_name="Прогноз"
    )

    action_type = models.CharField(
        max_length=30,
        choices=ACTION_TYPES,
        verbose_name="Тип действия"
    )

    comment = models.TextField(
        blank=True,
        verbose_name="Комментарий"
    )

    action_date = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата действия"
    )

    def __str__(self):
        return f"{self.get_action_type_display()} — {self.prediction}"

    class Meta:
        verbose_name = "Действие по прогнозу"
        verbose_name_plural = "Действия по прогнозам"
