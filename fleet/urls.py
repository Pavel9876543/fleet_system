from django.urls import path
from . import views
from .export import export_predictions_excel


urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path("vehicles/", views.vehicle_list, name="vehicle_list"),
    path("vehicles/<int:vehicle_id>/", views.vehicle_detail, name="vehicle_detail"),

    path("predictions/", views.prediction_list, name="prediction_list"),
    path("predictions/<int:prediction_id>/", views.prediction_detail, name="prediction_detail"),
    path("predictions/<int:prediction_id>/action/", views.add_action, name="add_action"),
    path("predictions/export/", export_predictions_excel, name="export_predictions"),
    path("predictions/history/", views.prediction_history, name="prediction_history"),


    path("generate/", views.generate_predictions, name="generate_predictions"),

    path("actions/", views.action_list, name="action_list"),

]
