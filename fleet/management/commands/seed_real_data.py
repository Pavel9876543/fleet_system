import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from fleet.models import Vehicle, VehicleNode, MaintenancePrediction


# ============================================================
# РЕАЛЬНЫЕ МОДЕЛИ СТРОИТЕЛЬНОЙ ТЕХНИКИ (строго по choices)
# ============================================================

REAL_VEHICLES = [
    # Экскаваторы
    ("CAT 320", "excavator"),
    ("Komatsu PC210", "excavator"),
    ("Volvo EC220", "excavator"),
    ("Hitachi ZX200", "excavator"),

    # Самосвалы
    ("КАМАЗ 6520", "truck"),
    ("MAN TGS 41.400", "truck"),
    ("Mercedes Arocs 4145", "truck"),
    ("Scania P440 Dump", "truck"),

    # Бульдозеры
    ("CAT D6R", "bulldozer"),
    ("Komatsu D65", "bulldozer"),
    ("Shantui SD16", "bulldozer"),

    # Автокраны
    ("XCMG QY25K", "crane"),
    ("Liebherr LTM 1050", "crane"),
    ("Ивановец КС-45717", "crane"),

    # Погрузчики
    ("Volvo L90G", "loader"),
    ("CAT 950M", "loader"),
    ("Doosan DL300", "loader"),

    # Грейдеры
    ("CAT 140K", "grader"),
    ("Volvo G940", "grader"),
]


# ============================================================
# УЗЛЫ И АГРЕГАТЫ
# ============================================================

NODE_TEMPLATES = [
    ("Engine", "engine", 20000),
    ("Hydraulic System", "hydraulic", 15000),
    ("Transmission", "transmission", 18000),
    ("Brakes", "brake", 12000),
    ("Undercarriage", "undercarriage", 16000),
]


# ============================================================
# MANAGEMENT COMMAND
# ============================================================

class Command(BaseCommand):
    help = "Создает реалистичный автопарк + узлы (ТО-1, ТО-2, Замена)"

    def handle(self, *args, **kwargs):

        self.stdout.write("\n⚙ Обновление тестовых данных...\n")

        # ====================================================
        # ВАЖНО: историю прогнозов НЕ удаляем
        # ====================================================

        self.stdout.write("🧹 Очистка только АКТИВНЫХ прогнозов...")
        MaintenancePrediction.objects.filter(status="active").delete()

        self.stdout.write("🧹 Очистка узлов...")
        VehicleNode.objects.all().delete()

        self.stdout.write("🚜 Очистка техники...")
        Vehicle.objects.all().delete()

        # ====================================================
        # Создание техники
        # ====================================================

        self.stdout.write("\n🚜 Создание автопарка...\n")

        for i, (name, vtype) in enumerate(REAL_VEHICLES, start=1):

            mileage = random.randint(5000, 150000)
            engine_hours = random.randint(300, 10000)

            # ✅ Только work или reserve
            status = random.choice([
                "work", "work", "work", "work",
                "reserve"
            ])

            vehicle = Vehicle.objects.create(
                name=name,
                vehicle_type=vtype,
                model=name,
                inventory_number=f"{vtype.upper()}-{1000+i}",
                mileage_km=mileage,
                engine_hours=engine_hours,
                status=status,
            )

            # ====================================================
            # Создание узлов
            # ====================================================

            for node_name, node_type, resource in NODE_TEMPLATES:

                # Делаем так, чтобы прогнозов replacement было много
                wear = random.choice([
                    random.randint(10, 40),   # нормальное состояние
                    random.randint(50, 70),   # повышенный износ
                    random.randint(80, 89),   # прогноз замены
                    random.randint(90, 98),   # критический прогноз
                ])

                VehicleNode.objects.create(
                    vehicle=vehicle,
                    name=node_name,
                    node_type=node_type,
                    current_wear_percent=wear,
                    resource_limit=resource,
                    last_replacement_date=date.today() - timedelta(
                        days=random.randint(30, 500)
                    )
                )

        self.stdout.write(self.style.SUCCESS("\n✅ Автопарк успешно создан!\n"))
        self.stdout.write("Теперь зайди в систему и нажми «Сформировать прогноз».\n")