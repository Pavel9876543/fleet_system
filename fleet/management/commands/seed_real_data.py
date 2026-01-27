import random
from datetime import date

from django.core.management.base import BaseCommand

from fleet.models import Vehicle, VehicleNode, MaintenancePrediction


class Command(BaseCommand):
    help = "Заполняет автопарк реальными тестовыми данными"

    def handle(self, *args, **kwargs):

        self.stdout.write("⏳ Очистка старых данных...")

        Vehicle.objects.all().delete()
        MaintenancePrediction.objects.all().delete()

        # ✅ ВАЖНО: используем ключи choices, а не русские названия
        vehicles = [
            # Экскаваторы
            ("excavator", "Volvo", "EC220", "ЭКС-001"),
            ("excavator", "CAT", "320D", "ЭКС-002"),
            ("excavator", "Komatsu", "PC200", "ЭКС-003"),
            ("excavator", "Hitachi", "ZX200", "ЭКС-004"),

            # Самосвалы
            ("truck", "КАМАЗ", "6520", "САМ-005"),
            ("truck", "Mercedes", "Arocs 4145", "САМ-006"),
            ("truck", "MAN", "TGS 41.400", "САМ-007"),
            ("truck", "Volvo", "FMX 460", "САМ-008"),

            # Бульдозеры
            ("bulldozer", "CAT", "D6R", "БУЛ-009"),
            ("bulldozer", "Komatsu", "D65EX", "БУЛ-010"),
            ("bulldozer", "Shantui", "SD16", "БУЛ-011"),

            # Автокраны
            ("crane", "XCMG", "QY25K", "КРН-012"),
            ("crane", "Liebherr", "LTM 1050", "КРН-013"),

            # Погрузчики
            ("loader", "JCB", "3CX", "ПГР-014"),
            ("loader", "CAT", "950H", "ПГР-015"),

            # Грейдеры
            ("grader", "Volvo", "G930", "ГРД-016"),
            ("grader", "CAT", "140M", "ГРД-017"),

            # Дополнительно
            ("excavator", "Doosan", "DX225", "ЭКС-018"),
            ("truck", "Scania", "P410", "САМ-019"),
            ("bulldozer", "ЧТЗ", "Т-170", "БУЛ-020"),
        ]

        nodes = [
            "Двигатель",
            "Гидравлическая система",
            "Трансмиссия",
            "Ходовая часть",
            "Тормозная система",
            "Электрооборудование",
        ]

        self.stdout.write("🚜 Создание техники...")

        created = 0

        for vehicle_type, brand, model, inv in vehicles:

            # ----------------------------
            # Разные пробеги и моточасы
            # ----------------------------

            mileage = random.randint(3000, 35000)
            hours = random.randint(200, 8500)

            # Часть техники будет близко к ТО
            if created % 3 == 0:
                mileage = random.randint(9000, 12000)

            if created % 4 == 0:
                hours = random.randint(4700, 6000)

            status = random.choice([
                "work", "work", "work", "work",
                "reserve"
            ])

            name = f"{brand} {model}"

            v = Vehicle.objects.create(
                name=name,
                vehicle_type=vehicle_type,
                model=model,
                inventory_number=inv,
                mileage_km=mileage,
                engine_hours=hours,
                status=status
            )

            # ----------------------------
            # Разный износ узлов
            # ----------------------------

            for node_name in nodes:

                # Разные уровни износа
                wear = random.choice([40, 55, 65, 75, 82, 88, 95])

                VehicleNode.objects.create(
                    vehicle=v,
                    name=node_name,
                    current_wear_percent=wear,
                    resource_limit=10000
                )

            created += 1

        self.stdout.write(self.style.SUCCESS(f"✅ Создано техники: {created}"))