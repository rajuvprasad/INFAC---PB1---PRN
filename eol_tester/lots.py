"""Grouping good cables into lots and printing a label for each lot."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Callable

from . import labels
from .data.lots import Lots
from .domain import LotLabel, LotSettings, Model
from .printing import Printer, PrintError


@dataclass(frozen=True)
class LotProgress:
    lot_number: int
    count: int
    size: int
    total_today: int
    first_trace_code: str
    last_trace_code: str


class LotTracker:
    """Follows the lot being filled for one part.

    The state is rebuilt from the database by start(), so a crash or restart in
    the middle of a lot carries on where it stopped.
    """

    def __init__(
        self,
        *,
        store: Lots,
        printer: Printer,
        printer_name: str,
        model: Model,
        settings: LotSettings,
        template: bytes,
        employee_code: str,
        on_print_error: Callable[[LotLabel, PrintError], None],
        clock: Callable[[], datetime] = datetime.now,
    ):
        if settings.lot_size <= 0:
            raise ValueError("The lot size must be at least 1")
        self._store = store
        self._printer = printer
        self._printer_name = printer_name
        self._model = model
        self._lot_size = settings.lot_size
        self._template = template
        self._employee_code = employee_code
        self._on_print_error = on_print_error
        self._clock = clock
        self.work_date: date | None = None
        self._lot_number = 1
        self._pending: list[str] = []
        self._total = 0

    @property
    def progress(self) -> LotProgress:
        return LotProgress(
            lot_number=self._lot_number,
            count=len(self._pending),
            size=self._lot_size,
            total_today=self._total,
            first_trace_code=self._pending[0] if self._pending else "",
            last_trace_code=self._pending[-1] if self._pending else "",
        )

    def start(self, work_date: date) -> None:
        """Pick up the day's good cables that are not in a lot yet."""
        part = self._model.part_number
        self.work_date = work_date
        self._lot_number = self._store.last_number(part, work_date) + 1
        codes = self._store.good_trace_codes(part, work_date)
        self._total = len(codes)
        self._pending = codes[self._store.cables_in_lots(part, work_date) :]
        self._close_full_lots()

    def add(self, trace_code: str) -> None:
        self._pending.append(trace_code)
        self._total += 1
        self._close_full_lots()

    def close_partial(self) -> None:
        """Label whatever is left, for the end of a session or of a day."""
        if self._pending:
            self._close(len(self._pending))

    def _close_full_lots(self) -> None:
        while len(self._pending) >= self._lot_size:
            self._close(self._lot_size)

    def _close(self, size: int) -> None:
        codes = self._pending[:size]
        lot = LotLabel(
            part_number=self._model.part_number,
            model_name=self._model.model_name,
            work_date=self.work_date,
            number=self._lot_number,
            size=size,
            first_trace_code=codes[0],
            last_trace_code=codes[-1],
            employee_code=self._employee_code,
            print_time=f"{self._clock():%I:%M:%S %p}",
        )
        # Record first: if the printer fails, the lot can be reprinted from Lot Labels.
        self._store.add(lot)
        self._pending = self._pending[size:]
        self._lot_number += 1
        try:
            self._printer.send(self._printer_name, labels.lot_label(self._template, lot))
        except PrintError as error:
            self._on_print_error(lot, error)
        else:
            self._store.mark_printed(lot)
