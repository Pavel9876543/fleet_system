from datetime import date, timedelta

import openpyxl
from django.http import HttpResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.db.models import Count
from django.contrib import messages

from .models import (
    Vehicle,
    VehicleNode,
    MaintenancePrediction,
    MaintenanceAction
)

from django.db.models import Q


# ======================================================
# ДАШБОРД
# ======================================================

def dashboard(request):
    vehicles = Vehicle.objects.all()

    total = vehicles.count()
    in_work = vehicles.filter(status="work").count()
    reserve = vehicles.filter(status="reserve").count()

    urgent_predictions = MaintenancePrediction.objects.filter(
        urgency__in=["high", "critical"],
        status="active"
    ).order_by("predicted_date")[:10]

    context = {
        "total": total,
        "in_work": in_work,
        "reserve": reserve,
        "urgent_predictions": urgent_predictions,
    }

    return render(request, "fleet/dashboard.html", context)


# ======================================================
# СПИСОК ТЕХНИКИ
# ======================================================

def vehicle_list(request):
    vehicles = Vehicle.objects.all().order_by("name")

    return render(request, "fleet/vehicle_list.html", {
        "vehicles": vehicles
    })

# ======================================================
# СПИСОК ПРОГНОЗОВ
# ======================================================
def prediction_list(request):

    predictions = MaintenancePrediction.objects.select_related(
        "vehicle", "node"
    ).filter(status="active")

    # --- Тип техники ---
    vehicle_type = request.GET.get("vehicle_type", "").strip()
    if vehicle_type:
        predictions = predictions.filter(vehicle__vehicle_type=vehicle_type)

    # --- Срочность ---
    urgency = request.GET.get("urgency", "").strip()
    if urgency:
        predictions = predictions.filter(urgency=urgency)

    # --- Узел (по названию!) ---
    node_name = request.GET.get("node", "").strip()
    if node_name:
        predictions = predictions.filter(node__name=node_name)

    # --- Поиск ---
    search = request.GET.get("search", "").strip()
    if search:
        predictions = predictions.filter(
            Q(description__icontains=search) |
            Q(reason__icontains=search) |
            Q(vehicle__name__icontains=search)
        )

    predictions = predictions.order_by("predicted_date")

    context = {
        "predictions": predictions,
        "vehicle_types": Vehicle.VEHICLE_TYPES,
        "urgency_levels": MaintenancePrediction.URGENCY_LEVELS,

        # список уникальных названий узлов
        "nodes": MaintenancePrediction.objects.filter(
            status="active",
            node__isnull=False
        ).values_list("node__name", flat=True).distinct().order_by("node__name"),

        # выбранные значения
        "selected_vehicle_type": vehicle_type,
        "selected_urgency": urgency,
        "selected_node": node_name,
        "search_query": search,
    }

    return render(request, "fleet/prediction_list.html", context)



# ======================================================
# КАРТОЧКА ТЕХНИКИ
# ======================================================

def vehicle_detail(request, vehicle_id):
    vehicle = get_object_or_404(Vehicle, id=vehicle_id)

    nodes = vehicle.nodes.all()
    predictions = vehicle.predictions.filter(status="active")

    return render(request, "fleet/vehicle_detail.html", {
        "vehicle": vehicle,
        "nodes": nodes,
        "predictions": predictions
    })

# ======================================================
# ДЕТАЛИ ПРОГНОЗА
# ======================================================

def prediction_detail(request, prediction_id):
    prediction = get_object_or_404(
        MaintenancePrediction,
        id=prediction_id
    )

    actions = prediction.actions.all().order_by("-action_date")

    return render(request, "fleet/prediction_detail.html", {
        "prediction": prediction,
        "actions": actions
    })


# ======================================================
# ДОБАВЛЕНИЕ ДЕЙСТВИЯ
# ======================================================

def add_action(request, prediction_id):
    """
    Добавляет действие инженера по прогнозу.

    Если выбрано действие "close":
    - прогноз закрывается (status="done")
    - если это ТО → фиксируется дата последнего ТО у техники
    - если это замена узла → фиксируется дата замены у узла и у техники
    """

    prediction = get_object_or_404(
        MaintenancePrediction,
        id=prediction_id
    )

    if request.method == "POST":

        action_type = request.POST.get("action_type")
        comment = request.POST.get("comment", "").strip()

        # 1) Создаем запись действия
        MaintenanceAction.objects.create(
            prediction=prediction,
            action_type=action_type,
            comment=comment
        )

        # 2) Если действие = закрыть прогноз
        if action_type == "close":

            # закрываем прогноз
            prediction.status = "done"
            prediction.save()

            # ==================================================
            # ТО-1 / ТО-2
            # ==================================================
            if prediction.event_type in ["to1", "to2"]:

                vehicle = prediction.vehicle
                vehicle.last_service_date = date.today()
                vehicle.save()

                messages.success(
                    request,
                    f"ТО выполнено для техники: {vehicle.name}"
                )

            # ==================================================
            # ЗАМЕНА УЗЛА
            # ==================================================
            elif prediction.event_type == "replacement" and prediction.node:

                node = prediction.node
                vehicle = prediction.vehicle

                # обновляем узел
                node.current_wear_percent = 5
                node.last_replacement_date = date.today()
                node.save()

                # обновляем технику (общая дата последней замены)
                vehicle.last_replacement_date = date.today()
                vehicle.save()

                messages.success(
                    request,
                    f"Замена узла выполнена: {node.name} ({vehicle.name})"
                )

            else:
                messages.success(request, "Прогноз закрыт")

        else:
            messages.success(request, "Действие добавлено")

        return redirect(
            "prediction_detail",
            prediction_id=prediction.id
        )

    return render(request, "fleet/add_action.html", {
        "prediction": prediction
    })


# ======================================================
# АЛГОРИТМ ПРОГНОЗА ТО
# ======================================================

def generate_predictions(request):

    from .services.prediction_engine import MaintenancePredictionEngine

    engine = MaintenancePredictionEngine()
    engine.run()

    messages.success(request, "Прогноз обновлён")
    return redirect("prediction_list")


def prediction_history(request):

    predictions = MaintenancePrediction.objects.exclude(
        status="active"
    ).order_by("-created_at")

    return render(request, "fleet/prediction_history.html", {
        "predictions": predictions
    })

# ======================================================
# СПИСОК ВСЕХ ДЕЙСТВИЙ
# ======================================================

def action_list(request):
    """
    Страница: Все действия инженеров по прогнозам
    """

    actions = MaintenanceAction.objects.select_related(
        "prediction",
        "prediction__vehicle",
        "prediction__node"
    ).order_by("-action_date")

    return render(request, "fleet/action_list.html", {
        "actions": actions
    })