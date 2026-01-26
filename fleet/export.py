import openpyxl
from django.http import HttpResponse
from .models import MaintenancePrediction


def export_predictions_excel(request):
    predictions = MaintenancePrediction.objects.select_related(
        "vehicle", "node"
    ).all()

    # --- фильтры такие же как в prediction_list ---
    vehicle_type = request.GET.get("vehicle_type", "").strip()
    urgency = request.GET.get("urgency", "").strip()
    node_id = request.GET.get("node", "").strip()
    search = request.GET.get("search", "").strip()

    if vehicle_type:
        predictions = predictions.filter(vehicle__vehicle_type=vehicle_type)

    if urgency:
        predictions = predictions.filter(urgency=urgency)

    if node_id:
        predictions = predictions.filter(node_id=node_id)

    if search:
        predictions = predictions.filter(
            Q(description__icontains=search) |
            Q(reason__icontains=search) |
            Q(vehicle__name__icontains=search) |
            Q(node__name__icontains=search)
        )

    # --- создаём Excel ---
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Прогноз ТО"

    ws.append([
        "Техника", "Событие", "Узел",
        "Дата", "Срочность", "Причина"
    ])

    for p in predictions:
        ws.append([
            p.vehicle.name,
            p.get_event_type_display(),
            p.node.name if p.node else "-",
            str(p.predicted_date),
            p.get_urgency_display(),
            p.reason
        ])

    response = HttpResponse(
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    response["Content-Disposition"] = "attachment; filename=predictions.xlsx"

    wb.save(response)
    return response
