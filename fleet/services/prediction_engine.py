from datetime import date, timedelta

from ..models import (
    Vehicle,
    VehicleNode,
    MaintenancePrediction
)


# =====================================================
# НОРМАТИВНЫЕ ПАРАМЕТРЫ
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

WEAR_THRESHOLDS = {
    "medium": 60,
    "high": 80,
    "critical": 90
}


# =====================================================
# КЛАСС ПРОГНОЗИРОВАНИЯ
# =====================================================

class MaintenancePredictionEngine:
    """
    Основной алгоритм расчета прогноза ТО и замены узлов
    """

    # -------------------------------------------------
    def run(self):
        """
        Главная точка запуска алгоритма
        """
        vehicles = Vehicle.objects.filter(status="work")

        for vehicle in vehicles:
            self._predict_planned_to(vehicle)
            self._predict_node_replacement(vehicle)

    # =================================================
    # ПРОГНОЗ ПЛАНОВОГО ТО
    # =================================================

    def _predict_planned_to(self, vehicle):
        """
        Формирование прогноза ТО-1 и ТО-2
        """

        for to_type, rule in TO_RULES.items():

            km_limit = rule["km"]
            hour_limit = rule["engine_hours"]

            km_left = km_limit - (vehicle.mileage_km % km_limit)
            hours_left = hour_limit - (vehicle.engine_hours % hour_limit)

            # условие необходимости прогноза
            if km_left <= 1000 or hours_left <= 50:

                predicted_date = date.today() + timedelta(days=7)

                self._create_prediction(
                    vehicle=vehicle,
                    event_type=to_type,
                    description=f"Плановое {to_type.upper()}",
                    predicted_date=predicted_date,
                    predicted_mileage=vehicle.mileage_km + km_left,
                    predicted_engine_hours=vehicle.engine_hours + hours_left,
                    urgency="medium",
                    reason="Расчет по нормативному регламенту ТО"
                )

    # =================================================
    # ПРОГНОЗ ЗАМЕНЫ УЗЛОВ
    # =================================================

    def _predict_node_replacement(self, vehicle):
        """
        Анализ состояния узлов и прогноз замены
        """

        nodes = VehicleNode.objects.filter(vehicle=vehicle)

        for node in nodes:

            wear = node.current_wear_percent

            if wear < WEAR_THRESHOLDS["medium"]:
                continue

            urgency = self._define_urgency(wear)

            predicted_hours = self._calculate_remaining_resource(node)

            predicted_date = date.today() + timedelta(
                days=max(3, int((100 - wear) * 1.2))
            )

            self._create_prediction(
                vehicle=vehicle,
                node=node,
                event_type="replacement",
                description=f"Прогноз замены узла: {node.name}",
                predicted_date=predicted_date,
                predicted_engine_hours=predicted_hours,
                wear_percent=wear,
                urgency=urgency,
                reason=self._define_reason(wear)
            )

    # =================================================
    # ВСПОМОГАТЕЛЬНЫЕ МЕТОДЫ
    # =================================================

    def _define_urgency(self, wear):
        """
        Определение срочности
        """
        if wear >= WEAR_THRESHOLDS["critical"]:
            return "critical"
        elif wear >= WEAR_THRESHOLDS["high"]:
            return "high"
        else:
            return "medium"

    # -------------------------------------------------

    def _define_reason(self, wear):
        """
        Формирование причины прогноза
        """
        if wear >= 90:
            return "Критический уровень износа узла"
        elif wear >= 80:
            return "Повышенный износ узла"
        else:
            return "Расчет по остаточному ресурсу"

    # -------------------------------------------------

    def _calculate_remaining_resource(self, node):
        """
        Расчет остаточного ресурса узла
        """
        remaining_percent = 100 - node.current_wear_percent
        return int(node.resource_limit * remaining_percent / 100)

    # -------------------------------------------------

    def _create_prediction(
        self,
        vehicle,
        event_type,
        description,
        predicted_date,
        urgency,
        reason,
        node=None,
        predicted_mileage=None,
        predicted_engine_hours=None,
        wear_percent=None
    ):
        """
        Создание прогноза с защитой от дублирования
        """

        exists = MaintenancePrediction.objects.filter(
            vehicle=vehicle,
            node=node,
            event_type=event_type,
            status="active"
        ).exists()

        if exists:
            return

        MaintenancePrediction.objects.create(
            vehicle=vehicle,
            node=node,
            event_type=event_type,
            description=description,
            predicted_date=predicted_date,
            predicted_mileage=predicted_mileage,
            predicted_engine_hours=predicted_engine_hours,
            wear_percent=wear_percent,
            urgency=urgency,
            reason=reason
        )
