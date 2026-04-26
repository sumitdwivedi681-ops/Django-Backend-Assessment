from django.urls import path
from .views import route_planner, health_check

urlpatterns = [
    path("health/", health_check),
    path("route/", route_planner),
]
