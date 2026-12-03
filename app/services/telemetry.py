import time
from typing import List, Optional, Any
from app.schemas import ToolTraceItem

class TelemetryTracker:
    def __init__(self):
        self._start_time = time.perf_counter()
        self.traces: List[ToolTraceItem] = []

    def record_stage(
        self,
        stage: str,
        tool_name: Optional[str] = None,
        input_data: Optional[Any] = None,
        output_data: Optional[Any] = None,
        duration_ms: float = 0.0,
        status: str = "ok"
    ) -> None:
        self.traces.append(
            ToolTraceItem(
                stage=stage,
                tool_name=tool_name,
                input=input_data,
                output=output_data,
                elapsed_ms=round(duration_ms, 2),
                status=status
            )
        )

    def total_elapsed_ms(self) -> float:
        return round((time.perf_counter() - self._start_time) * 1000, 2)
