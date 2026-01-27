from datetime import date, timedelta

from ..models import (
    Vehicle,
    VehicleNode,
    MaintenancePrediction
)

# =====================================================
# НОРМАТИВНЫЕ ПАРАМЕТРЫ ТО
# =====================================================

TO_RULES = {
    "to1": {
        "km": 5000,
        "engine_hours": 250
    },
    "to2": {
        "km": 10000,
        "engine_hours": 500
    }
}

# Узел требует замены при износе ≥ 80%
NODE_REPLACEMENT_LIMIT = 80


# =====================================================
# ОСНОВНОЙ ДВИЖОК ПРОГНОЗА
# =====================================================

class MaintenancePredictionEngine:
    """
    Формирует прогнозы только по:
    - ТО-1
    - ТО-2
    - Замене узлов

    Срочность строго:
    - medium (Средняя)
    - high (Высокая)
    - critical (Критическая)
    """

    def run(self):

        vehicles = Vehicle.objects.filter(status="work")

        for vehicle in vehicles:
            self._predict_planned_to(vehicle)
            self._predict_node_replacement(vehicle)

    # =================================================
    # ПРОГНОЗ ТО-1 / ТО-2
    # =================================================

    def _predict_planned_to(self, vehicle):

        for to_type, rule in TO_RULES.items():

            km_limit = rule["km"]
            hour_limit = rule["engine_hours"]

            km_left = km_limit - (vehicle.mileage_km % km_limit)
            hours_left = hour_limit - (vehicle.engine_hours % hour_limit)

            # ----------------------------
            # Срочность ТО
            # ----------------------------

            urgency = None
            days = None

            # Критично (просрочено)
            if km_left <= 0 or hours_left <= 0:
                urgency = "critical"
                days = 1

            # Высокая срочность
            elif km_left <= 300 or hours_left <= 20:
                urgency = "high"
                days = 3

            # Средняя срочность
            elif km_left <= 1000 or hours_left <= 50:
                urgency = "medium"
                days = 7

            # Если ТО далеко → прогноз не создаём
            else:
                continue

            self._create_or_update_prediction(
                vehicle=vehicle,
                event_type=to_type,
                description=f"Плановое {to_type.upper()}",
                predicted_date=date.today() + timedelta(days=days),
                urgency=urgency,
                reason="Расчёт по нормативному регламенту ТО"
            )

    # =================================================
    # ПРОГНОЗ ЗАМЕНЫ УЗЛОВ
    # =================================================

    def _predict_node_replacement(self, vehicle):

        nodes = VehicleNode.objects.filter(vehicle=vehicle)

        for node in nodes:

            wear = node.current_wear_percent

            if wear < NODE_REPLACEMENT_LIMIT:
                continue

            # ----------------------------
            # Срочность замены узла
            # ----------------------------

            if wear >= 95:
                urgency = "critical"
                days = 2
                reason = "Критический уровень износа узла"

            elif wear >= 90:
                urgency = "high"
                days = 5
                reason = "Высокий износ узла"

            else:
                urgency = "medium"
                days = 10
                reason = "Повышенный износ узла"

            self._create_or_update_prediction(
                vehicle=vehicle,
                node=node,
                event_type="replacement",
                description=f"Замена узла: {node.name}",
                predicted_date=date.today() + timedelta(days=days),
                urgency=urgency,
                reason=reason
            )

    # =================================================
    # СОЗДАНИЕ ИЛИ ОБНОВЛЕНИЕ (без дублей)
    # =================================================

    def _create_or_update_prediction(
        self,
        vehicle,
        event_type,
        description,
        predicted_date,
        urgency,
        reason,
        node=None
    ):

        active = MaintenancePrediction.objects.filter(
            vehicle=vehicle,
            node=node,
            event_type=event_type,
            status="active"
        ).first()

        if active:
            active.description = description
            active.predicted_date = predicted_date
            active.urgency = urgency
            active.reason = reason
            active.save()
            return active

        return MaintenancePrediction.objects.create(
            vehicle=vehicle,
            node=node,
            event_type=event_type,
            description=description,
            predicted_date=predicted_date,
            urgency=urgency,
            reason=reason,
            status="active"
        )