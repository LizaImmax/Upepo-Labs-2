"""1,200 sample orders for the Chakula Express partner API (synthetic, generated the same way every time)."""
import random
from datetime import datetime, timedelta

_rng = random.Random(7)
_restaurants = ["Mama Rwanda Kitchen", "Kigali Grill", "Nyamirambo Bites", "Lake Kivu Fish", "Remera Pizza"]
_statuses = ["delivered"] * 8 + ["cancelled", "in_progress"]
_start = datetime(2026, 11, 1, 8, 0)

ORDERS = [
    {
        "id": n,
        "restaurant": _rng.choice(_restaurants),
        "placed_at": (_start + timedelta(minutes=37 * n)).isoformat(),
        "status": _rng.choice(_statuses),
        "total_rwf": _rng.randrange(1500, 25000, 500),
    }
    for n in range(1, 1201)
]
