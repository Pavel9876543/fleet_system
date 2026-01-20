from django.db import models


# ======================================================
# 1. ТЕХНИКА
# ======================================================

class Vehicle(models.Model):
    """
    Единица строительной техники автопарка
    """

    VEHICLE_TYPES = [
        ("excavator", "Экскаватор"),
        ("truck", "Самосвал"),
        ("bulldozer", "Бульдозер"),
        ("crane", "Автокран"),
        ("loader", "Погрузчик"),
        ("grader", "Автогрейдер"),
    ]

    STATUS_CHOICES = [
        ("work", "В работе"),
        ("repair", "В ремонте"),
        ("reserve", "В резерве"),
    ]

    name = models.CharField(
        max_length=150,
        verbose_name="Наименование техники"
    )

    vehicle_type = models.CharField(
        max_length=30,
        choices=VEHICLE_TYPES,
        verbose_name="Тип техники"
    )

    model = models.CharField(
        max_length=100,
        verbose_name="Модель"
    )

    inventory_number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name="Инвентарный номер"
    )

    mileage_km = models.PositiveIntegerField(
        default=0,
        verbose_name="Пробег (км)"
    )

    engine_hours = models.PositiveIntegerField(
        default=0,
        verbose_name="Наработка (моточасы)"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="work",
        verbose_name="Текущий статус"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата добавления"
    )

    def __str__(self):
        return f"{self.name} ({self.inventory_number})"

    class Meta:
        verbose_name = "Техника"
        verbose_name_plural = "Автопарк"


# ======================================================
# 2. УЗЛЫ И АГРЕГАТЫ
# ======================================================

class VehicleNode(models.Model):
    """
    Узлы и агрегаты конкретной единицы техники
    """

    NODE_TYPES = [
        ("engine", "Двигатель"),
        ("hydraulic", "Гидравлическая система"),
        ("transmission", "Трансмиссия"),
        ("undercarriage", "Ходовая часть"),
        ("brake", "Тормозная система"),
        ("electric", "Электрооборудование"),
    ]

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="nodes",
        verbose_name="Техника"
    )

    name = models.CharField(
        max_length=100,
        verbose_name="Название узла"
    )

    node_type = models.CharField(
        max_length=50,
        choices=NODE_TYPES,
        verbose_name="Тип узла"
    )

    current_wear_percent = models.PositiveSmallIntegerField(
        verbose_name="Текущий износ (%)"
    )

    resource_limit = models.PositiveIntegerField(
        verbose_name="Нормативный ресурс (м/ч или км)"
    )

    last_replacement_date = models.DateField(
        null=True,
        blank=True,
        verbose_name="Дата последней замены"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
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
    """
    Прогнозируемое техническое событие
    """

    EVENT_TYPES = [
        ("to1", "ТО-1"),
        ("to2", "ТО-2"),
        ("inspection", "Проверка"),
        ("replacement", "Замена узла"),
        ("repair", "Ремонт"),
    ]

    URGENCY_LEVELS = [
        ("low", "Низкая"),
        ("medium", "Средняя"),
        ("high", "Высокая"),
        ("critical", "Критическая"),
    ]

    STATUS_CHOICES = [
        ("active", "Активно"),
        ("planned", "Запланировано"),
        ("done", "Выполнено"),
        ("cancelled", "Отменено"),
    ]

    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.CASCADE,
        related_name="predictions",
        verbose_name="Техника"
    )

    node = models.ForeignKey(
        VehicleNode,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="predictions",
        verbose_name="Узел"
    )

    event_type = models.CharField(
        max_length=30,
        choices=EVENT_TYPES,
        verbose_name="Тип события"
    )

    description = models.CharField(
        max_length=255,
        verbose_name="Описание"
    )

    predicted_date = models.DateField(
        verbose_name="Прогнозируемая дата"
    )

    predicted_mileage = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Прогнозируемый пробег"
    )

    predicted_engine_hours = models.PositiveIntegerField(
        null=True,
        blank=True,
        verbose_name="Прогнозируемые моточасы"
    )

    wear_percent = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        verbose_name="Износ (%)"
    )

    urgency = models.CharField(
        max_length=20,
        choices=URGENCY_LEVELS,
        verbose_name="Срочность"
    )

    reason = models.TextField(
        verbose_name="Причина прогноза"
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="active",
        verbose_name="Статус прогноза"
    )

    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Дата формирования прогноза"
    )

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
