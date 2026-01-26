from datetime import date, timedelta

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
    in_repair = vehicles.filter(status="repair").count()
    reserve = vehicles.filter(status="reserve").count()

    urgent_predictions = MaintenancePrediction.objects.filter(
        urgency__in=["high", "critical"],
        status="active"
    ).order_by("predicted_date")[:10]

    context = {
        "total": total,
        "in_work": in_work,
        "in_repair": in_repair,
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
    ).all()

    # --- Получаем фильтры ---
    vehicle_type = request.GET.get("vehicle_type", "").strip()
    urgency = request.GET.get("urgency", "").strip()
    node_id = request.GET.get("node", "").strip()

    # --- Поиск (убираем пробелы по краям) ---
    search = request.GET.get("search", "").strip()

    # --- Фильтр: тип техники ---
    if vehicle_type:
        predictions = predictions.filter(vehicle__vehicle_type=vehicle_type)

    # --- Фильтр: срочность ---
    if urgency:
        predictions = predictions.filter(urgency=urgency)

    # --- Фильтр: узел ---
    if node_id:
        predictions = predictions.filter(node_id=node_id)

    # --- Поиск по тексту ---
    if search:
        predictions = predictions.filter(
            Q(description__icontains=search) |
            Q(reason__icontains=search) |
            Q(vehicle__name__icontains=search) |
            Q(node__name__icontains=search)
        )

    predictions = predictions.order_by("predicted_date")

    context = {
        "predictions": predictions,

        # данные для выпадающих фильтров
        "vehicle_types": Vehicle.VEHICLE_TYPES,
        "urgency_levels": MaintenancePrediction.URGENCY_LEVELS,
        "nodes": VehicleNode.objects.all(),

        # выбранные значения
        "selected_vehicle_type": vehicle_type,
        "selected_urgency": urgency,
        "selected_node": node_id,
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
    prediction = get_object_or_404(
        MaintenancePrediction,
        id=prediction_id
    )

    if request.method == "POST":
        action_type = request.POST.get("action_type")
        comment = request.POST.get("comment", "")

        MaintenanceAction.objects.create(
            prediction=prediction,
            action_type=action_type,
            comment=comment
        )

        messages.success(request, "Действие добавлено")
        return redirect("prediction_detail", prediction_id=prediction.id)

    return render(request, "fleet/add_action.html", {
        "prediction": prediction
    })


# ======================================================
# АЛГОРИТМ ПРОГНОЗА ТО
# ======================================================

def generate_predictions(request):
    """
    Кнопка: «Сформировать прогноз ТО»
    """

    today = date.today()
    created = 0

    for vehicle in Vehicle.objects.all():

        # ---------- ПРОГНОЗ ТО-1 ----------
        if vehicle.mileage_km >= 9000:
            MaintenancePrediction.objects.create(
                vehicle=vehicle,
                event_type="to1",
                description="Плановое ТО-1",
                predicted_date=today + timedelta(days=10),
                predicted_mileage=vehicle.mileage_km + 1000,
                urgency="medium",
                reason="Достигнут нормативный пробег ТО-1"
            )
            created += 1

        # ---------- ПРОГНОЗ ТО-2 ----------
        if vehicle.engine_hours >= 4800:
            MaintenancePrediction.objects.create(
                vehicle=vehicle,
                event_type="to2",
                description="Плановое ТО-2",
                predicted_date=today + timedelta(days=5),
                predicted_engine_hours=vehicle.engine_hours + 200,
                urgency="high",
                reason="Приближение нормативной наработки ТО-2"
            )
            created += 1

        # ---------- ПРОГНОЗ УЗЛОВ ----------
        for node in vehicle.nodes.all():
            if node.current_wear_percent >= 80:
                MaintenancePrediction.objects.create(
                    vehicle=vehicle,
                    node=node,
                    event_type="replacement",
                    description=f"Замена узла: {node.name}",
                    predicted_date=today + timedelta(days=7),
                    wear_percent=node.current_wear_percent,
                    urgency="critical",
                    reason="Критический уровень износа узла"
                )
                created += 1

    messages.success(request, f"Создано прогнозов: {created}")
    return redirect("prediction_list")
