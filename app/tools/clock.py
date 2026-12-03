from datetime import datetime
import time
from typing import Dict, Any

def get_current_time() -> Dict[str, Any]:
    now = datetime.now()
    tz_name = time.tzname[time.daylight] if time.daylight else time.tzname[0]
    return {
        "datetime": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "timezone": tz_name,
        "day_of_week": now.strftime("%A")
    }
