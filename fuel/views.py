from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import RouteRequestSerializer
from .services import build_route_plan

@api_view(["GET"])
def health_check(request):
    return Response({"status": "ok", "message": "Fuel route API is running"})

@api_view(["POST"])
def route_planner(request):
    serializer = RouteRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    try:
        result = build_route_plan(
            start=serializer.validated_data["start"],
            finish=serializer.validated_data["finish"],
        )
        return Response(result)
    except ValueError as exc:
        return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:
        return Response({"error": "Internal server error", "details": str(exc)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
