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
    """

    def run(self):
        """
        Запуск расчёта прогнозов для всего автопарка.
        """

        vehicles = Vehicle.objects.filter(status="work")

        for vehicle in vehicles:
            self._predict_planned_to(vehicle)
            self._predict_node_replacement(vehicle)

    # =================================================
    # ПРОГНОЗ ТО-1 / ТО-2
    # =================================================

    def _predict_planned_to(self, vehicle):
        """
        Прогноз планового ТО по нормативному пробегу/моточасам
        """

        for to_type, rule in TO_RULES.items():

            km_limit = rule["km"]
            hour_limit = rule["engine_hours"]

            km_left = km_limit - (vehicle.mileage_km % km_limit)
            hours_left = hour_limit - (vehicle.engine_hours % hour_limit)

            # если ТО близко (<=1000 км или <=50 м/ч)
            if km_left <= 1000 or hours_left <= 50:

                self._create_or_update_prediction(
                    vehicle=vehicle,
                    event_type=to_type,
                    description=f"Плановое {to_type.upper()}",
                    predicted_date=date.today() + timedelta(days=7),
                    urgency="medium",
                    reason="Расчёт по нормативному регламенту ТО"
                )

    # =================================================
    # ПРОГНОЗ ЗАМЕНЫ УЗЛОВ
    # =================================================

    def _predict_node_replacement(self, vehicle):
        """
        Прогноз замены узлов по уровню износа
        """

        nodes = VehicleNode.objects.filter(vehicle=vehicle)

        for node in nodes:

            if node.current_wear_percent < NODE_REPLACEMENT_LIMIT:
                continue

            self._create_or_update_prediction(
                vehicle=vehicle,
                node=node,
                event_type="replacement",
                description=f"Замена узла: {node.name}",
                predicted_date=date.today() + timedelta(days=5),
                urgency="critical",
                reason="Критический уровень износа узла"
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
        """
        Если прогноз уже существует (active) → обновляем.
        Если нет → создаём новый.
        """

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