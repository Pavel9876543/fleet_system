import openpyxl
from django.http import HttpResponse
from django.db.models import Q

from .models import MaintenancePrediction


def export_predictions_excel(request):

    predictions = MaintenancePrediction.objects.select_related(
        "vehicle", "node"
    ).filter(status="active")

    # --- ФИЛЬТР тип техники ---
    vehicle_type = request.GET.get("vehicle_type", "").strip()
    if vehicle_type:
        predictions = predictions.filter(vehicle__vehicle_type=vehicle_type)

    # --- ФИЛЬТР срочность ---
    urgency = request.GET.get("urgency", "").strip()
    if urgency:
        predictions = predictions.filter(urgency=urgency)

    # --- ФИЛЬТР узел (по имени) ---
    node_name = request.GET.get("node", "").strip()
    if node_name:
        predictions = predictions.filter(node__name=node_name)

    # --- ПОИСК ---
    search = request.GET.get("search", "").strip()
    if search:
        predictions = predictions.filter(
            Q(description__icontains=search) |
            Q(reason__icontains=search) |
            Q(vehicle__name__icontains=search)
        )

    # --- Excel ---
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Прогнозы ТО"

    ws.append([
        "Техника",
        "Тип события",
        "Дата",
        "Срочность",
        "Узел",
        "Причина"
    ])

    for p in predictions:
        ws.append([
            p.vehicle.name,
            p.get_event_type_display(),
            str(p.predicted_date),
            p.get_urgency_display(),
            p.node.name if p.node else "-",
            p.reason
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = 'attachment; filename="predictions.xlsx"'

    wb.save(response)
    return response
