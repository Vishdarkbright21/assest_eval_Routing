from datetime import datetime, timedelta, timezone
from rest_framework import serializers


class LocationSerializer(serializers.Serializer):
    lat = serializers.FloatField(min_value=-90.0, max_value=90.0)
    lng = serializers.FloatField(min_value=-180.0, max_value=180.0)
    label = serializers.CharField(max_length=255)


class AnalyzeRequestSerializer(serializers.Serializer):
    origin = LocationSerializer()
    destination = LocationSerializer()
    departure_time = serializers.DateTimeField()
    load_weight_lb = serializers.IntegerField(min_value=1, max_value=80_000)
    interval_miles = serializers.ChoiceField(choices=["auto", "10", "25", "50"], default="auto")

    def validate_departure_time(self, value: datetime) -> datetime:
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        now = datetime.now(timezone.utc)
        if value < now - timedelta(hours=1):
            raise serializers.ValidationError("Departure time cannot be more than 1 hour in the past.")
        if value > now + timedelta(days=16):
            raise serializers.ValidationError("Departure time cannot exceed the 16-day forecast horizon.")
        return value.astimezone(timezone.utc)

    def validate(self, attrs: dict) -> dict:
        o = attrs["origin"]
        d = attrs["destination"]
        if abs(o["lat"] - d["lat"]) < 1e-4 and abs(o["lng"] - d["lng"]) < 1e-4:
            raise serializers.ValidationError("Origin and destination must differ.")
        return attrs
