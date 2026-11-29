import math
from decimal import ROUND_HALF_UP, Decimal

from django.conf import settings


def haversine_km(lat1, lng1, lat2, lng2):
    radius = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def road_distance_km(lat1, lng1, lat2, lng2):
    return haversine_km(lat1, lng1, lat2, lng2) * settings.ROAD_DISTANCE_FACTOR


def estimate_fare(vehicle_type, distance_km):
    conf = settings.RIDE_FARES[vehicle_type]
    raw = conf['base'] + conf['per_km'] * float(distance_km)
    fare = max(conf['min'], raw)
    rounded = Decimal(fare / 500).quantize(Decimal('1'), rounding=ROUND_HALF_UP) * 500
    return int(rounded)
