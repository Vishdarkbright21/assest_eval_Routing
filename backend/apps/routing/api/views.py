from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from apps.routing.clients.mapbox import MapboxClient, RoutingError
from apps.routing.domain.models import Location
from apps.routing.services.analyze import build_heatmap_for_analysis, run_analysis

from .serializers import AnalyzeRequestSerializer


class AnalyzeThrottle(AnonRateThrottle):
    scope = "analyze"


def _error_response(code: str, message: str, status_code: int, fields: dict | None = None) -> Response:
    payload: dict = {"error": {"code": code, "message": message}}
    if fields:
        payload["error"]["fields"] = fields
    return Response(payload, status=status_code)


class HealthView(APIView):
    def get(self, request):
        return Response({"status": "ok"})


class GeocodeView(APIView):
    def get(self, request):
        q = (request.query_params.get("q") or "").strip()
        if len(q) < 2:
            return Response([])
        try:
            results = MapboxClient().geocode(q)
            return Response(results)
        except RoutingError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)


class AnalyzeView(APIView):
    throttle_classes = [AnalyzeThrottle]

    def post(self, request):
        serializer = AnalyzeRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return _error_response(
                "VALIDATION_ERROR",
                "Invalid request parameters.",
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                fields=serializer.errors,
            )

        data = serializer.validated_data
        origin = Location(**data["origin"])
        destination = Location(**data["destination"])
        interval = data["interval_miles"]
        interval_val: str | int = int(interval) if interval != "auto" else "auto"

        try:
            result = run_analysis(
                origin=origin,
                destination=destination,
                departure_utc=data["departure_time"],
                load_weight_lb=data["load_weight_lb"],
                interval_miles=interval_val,
            )
            return Response(result, status=status.HTTP_200_OK)
        except RoutingError as exc:
            return _error_response(exc.code, exc.message, exc.status_code)


class HeatmapView(APIView):
    def get(self, request, analysis_id: str):
        data = build_heatmap_for_analysis(analysis_id)
        if data is None:
            return _error_response(
                "ANALYSIS_EXPIRED",
                "Analysis not found or expired. Please re-run the analysis.",
                status.HTTP_404_NOT_FOUND,
            )
        return Response(data, status=status.HTTP_200_OK)
