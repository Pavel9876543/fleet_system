import random
from datetime import date, timedelta

from django.core.management.base import BaseCommand

from fleet.models import Vehicle, VehicleNode

# Список реальных моделей техники
REAL_VEHICLES = [
    ("Caterpillar 797", "haul truck"),
    ("Liebherr T 282 B", "haul truck"),
    ("Komatsu 930E", "haul truck"),
    ("CAT 320", "excavator"),
    ("Volvo EC220", "excavator"),
    ("Hitachi ZX350", "excavator"),
    ("Doosan DX300", "excavator"),
    ("John Deere 750K", "bulldozer"),
    ("Komatsu WA380", "wheel loader"),
    ("Scania P-series", "truck"),
]

NODE_TEMPLATES = [
    ("Engine", 15000),
    ("Hydraulic Pump", 12000),
    ("Transmission", 14000),
    ("Brakes", 8000),
    ("Undercarriage", 10000),
]

class Command(BaseCommand):
    help = "Создание реальных тестовых данных для автопарка"

    def handle(self, *args, **kwargs):
        Vehicle.objects.all().delete()
        VehicleNode.objects.all().delete()

        for name, vtype in REAL_VEHICLES:
            # Реалистичные пробег и моточасы
            mileage = random.randint(5000, 50000)
            engine_hours = random.randint(500, 6000)

            last_maint_date = date.today() - timedelta(days=random.randint(30, 365))

            v = Vehicle.objects.create(
                name=name,
                vehicle_type=vtype,
                model=name,
                inventory_number=f"{name.split()[0][:3].upper()}-{random.randint(100,999)}",
                mileage_km=mileage,
                engine_hours=engine_hours,
                status=random.choice(["work", "repair", "reserve"])
            )

            # Добавление узлов с реалистичным износом
            for node_name, resource in random.sample(NODE_TEMPLATES, k=3):
                current_wear = random.randint(10, 95)  # процент износа до критичного
                VehicleNode.objects.create(
                    vehicle=v,
                    name=node_name,
                    node_type=node_name.lower(),
                    current_wear_percent=current_wear,
                    resource_limit=resource,
                    last_replacement_date=last_maint_date
                )

        self.stdout.write(self.style.SUCCESS("Тестовые данные автопарка успешно созданы"))
