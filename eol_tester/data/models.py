from __future__ import annotations

from datetime import datetime

from ..db import Database, Row
from ..domain import LotSettings, Model, SensorLabel, Spec


def _model(row: Row) -> Model:
    return Model(
        part_number=row["MM_PART_NUMBER"],
        model_name=row["MM_MODEL_NAME"],
        alc_code=row["MM_ALC_CODE"],
        plc_address=row["MM_PLC_ADDRESS"],
        label_template=row["MM_BARCODE_PRN_FILE_NAME"],
        image_path=row["MM_IMAGE_PATH"],
        vendor_code=row["MM_VENDOR_CODE"],
        eo_number=row["MM_EO_NUMBER"],
        special_data=row["MM_SPECIAL_DATA"],
        initial_id=row["MM_INITIAL_ID"],
        supplier_section=row["MM_SUPPLIER_SECTION"],
    )


class Models:
    """Parts, their limits, their sensor labels and their lot label settings."""

    def __init__(self, db: Database):
        self._db = db

    def active(self) -> list[Model]:
        rows = self._db.query("SELECT * FROM TBL_MODEL_MASTER WHERE MM_STATUS ORDER BY MM_PART_NUMBER")
        return [_model(row) for row in rows]

    def part_numbers(self) -> list[str]:
        rows = self._db.query("SELECT MM_PART_NUMBER FROM TBL_MODEL_MASTER ORDER BY MM_PART_NUMBER")
        return [row["MM_PART_NUMBER"] for row in rows]

    def is_active(self, part_number: str) -> bool:
        return bool(
            self._db.value("SELECT MM_STATUS FROM TBL_MODEL_MASTER WHERE MM_PART_NUMBER = %s", (part_number,))
        )

    def by_alc_code(self, alc_code: str) -> Model | None:
        row = self._db.query_one(
            "SELECT * FROM TBL_MODEL_MASTER WHERE MM_ALC_CODE = %s AND MM_STATUS", (alc_code,)
        )
        return self._with_details(_model(row)) if row else None

    def by_part_number(self, part_number: str) -> Model | None:
        row = self._db.query_one(
            "SELECT * FROM TBL_MODEL_MASTER WHERE MM_PART_NUMBER = %s", (part_number,)
        )
        return self._with_details(_model(row)) if row else None

    def _with_details(self, model: Model) -> Model:
        specs = self._db.query(
            "SELECT * FROM TBL_MODEL_SPECIFICATION WHERE MS_PART_NUMBER = %s ORDER BY MS_DEVICE",
            (model.part_number,),
        )
        model.specs = [
            Spec(
                device=row["MS_DEVICE"].upper(),
                description=row["MS_DESCRIPTION"],
                unit=row["MS_UNIT"],
                master_min=row["MS_MASTER_MIN"],
                master_max=row["MS_MASTER_MAX"],
                normal_min=row["MS_NORMAL_MIN"],
                normal_max=row["MS_NORMAL_MAX"],
            )
            for row in specs
        ]
        sensors = self._db.query(
            "SELECT * FROM TBL_MODEL_LABEL_DETAILS WHERE MLD_PART_NUMBER = %s ORDER BY ID",
            (model.part_number,),
        )
        model.sensors = [
            SensorLabel(
                label_id=row["MLD_LABEL_ID"],
                on_text=row["MLD_ON_STATUS"],
                off_text=row["MLD_OFF_STATUS"],
                x=row["MLD_X"],
                y=row["MLD_Y"],
                font=row["MLD_FONT"],
            )
            for row in sensors
        ]
        return model

    def is_taken(self, part_number: str, alc_code: str) -> bool:
        """Deleted parts still count: their history keeps using the part number."""
        return bool(
            self._db.value(
                "SELECT COUNT(*) FROM TBL_MODEL_MASTER WHERE MM_PART_NUMBER = %s OR MM_ALC_CODE = %s",
                (part_number, alc_code),
            )
        )

    def add(self, model: Model, user: str) -> None:
        now = datetime.now().replace(microsecond=0)
        with self._db.transaction() as cursor:
            cursor.execute(
                "INSERT INTO TBL_MODEL_MASTER (MM_PART_NUMBER, MM_MODEL_NAME, MM_ALC_CODE,"
                " MM_PLC_ADDRESS, MM_BARCODE_PRN_FILE_NAME, MM_IMAGE_PATH, MM_VENDOR_CODE,"
                " MM_EO_NUMBER, MM_SPECIAL_DATA, MM_INITIAL_ID, MM_SUPPLIER_SECTION,"
                " MM_CREATED_BY, MM_CREATED_DATE, MM_MODIFIED_BY, MM_MODIFIED_DATE, MM_STATUS)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, TRUE)",
                (
                    model.part_number,
                    model.model_name,
                    model.alc_code.upper(),
                    model.plc_address,
                    model.label_template,
                    model.image_path,
                    model.vendor_code,
                    model.eo_number,
                    model.special_data,
                    model.initial_id,
                    model.supplier_section,
                    user,
                    now,
                    user,
                    now,
                ),
            )
            self._write_details(cursor, model)

    def update(self, model: Model, user: str) -> None:
        """Save everything except the part number and ALC code, which identify the part."""
        with self._db.transaction() as cursor:
            cursor.execute(
                "UPDATE TBL_MODEL_MASTER SET MM_MODEL_NAME = %s, MM_PLC_ADDRESS = %s,"
                " MM_BARCODE_PRN_FILE_NAME = %s, MM_IMAGE_PATH = %s, MM_VENDOR_CODE = %s,"
                " MM_EO_NUMBER = %s, MM_SPECIAL_DATA = %s, MM_INITIAL_ID = %s,"
                " MM_SUPPLIER_SECTION = %s, MM_MODIFIED_BY = %s, MM_MODIFIED_DATE = %s"
                " WHERE MM_PART_NUMBER = %s",
                (
                    model.model_name,
                    model.plc_address,
                    model.label_template,
                    model.image_path,
                    model.vendor_code,
                    model.eo_number,
                    model.special_data,
                    model.initial_id,
                    model.supplier_section,
                    user,
                    datetime.now().replace(microsecond=0),
                    model.part_number,
                ),
            )
            self._write_details(cursor, model)

    @staticmethod
    def _write_details(cursor, model: Model) -> None:
        cursor.execute(
            "DELETE FROM TBL_MODEL_SPECIFICATION WHERE MS_PART_NUMBER = %s", (model.part_number,)
        )
        for spec in model.specs:
            cursor.execute(
                "INSERT INTO TBL_MODEL_SPECIFICATION (MS_PART_NUMBER, MS_DESCRIPTION, MS_DEVICE,"
                " MS_UNIT, MS_MASTER_MIN, MS_MASTER_MAX, MS_NORMAL_MIN, MS_NORMAL_MAX)"
                " VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    model.part_number,
                    spec.description,
                    spec.device,
                    spec.unit,
                    spec.master_min,
                    spec.master_max,
                    spec.normal_min,
                    spec.normal_max,
                ),
            )
        cursor.execute(
            "DELETE FROM TBL_MODEL_LABEL_DETAILS WHERE MLD_PART_NUMBER = %s", (model.part_number,)
        )
        for sensor in model.sensors:
            cursor.execute(
                "INSERT INTO TBL_MODEL_LABEL_DETAILS (MLD_LABEL_ID, MLD_PART_NUMBER, MLD_ON_STATUS,"
                " MLD_OFF_STATUS, MLD_X, MLD_Y, MLD_FONT) VALUES (%s, %s, %s, %s, %s, %s, %s)",
                (
                    sensor.label_id,
                    model.part_number,
                    sensor.on_text,
                    sensor.off_text,
                    sensor.x,
                    sensor.y,
                    sensor.font,
                ),
            )

    def deactivate(self, part_number: str, user: str) -> None:
        self._db.execute(
            "UPDATE TBL_MODEL_MASTER SET MM_STATUS = FALSE, MM_MODIFIED_BY = %s,"
            " MM_MODIFIED_DATE = %s WHERE MM_PART_NUMBER = %s",
            (user, datetime.now().replace(microsecond=0), part_number),
        )

    def lot_settings(self, part_number: str) -> LotSettings | None:
        row = self._db.query_one(
            "SELECT PRN_FILE_NAME, LOT_SIZE FROM TBL_LOT_LABEL_SETTINGS WHERE PART_NUMBER = %s",
            (part_number,),
        )
        return LotSettings(row["PRN_FILE_NAME"], row["LOT_SIZE"]) if row else None

    def save_lot_settings(self, part_number: str, settings: LotSettings) -> None:
        self._db.execute(
            "INSERT INTO TBL_LOT_LABEL_SETTINGS (PART_NUMBER, PRN_FILE_NAME, LOT_SIZE)"
            " VALUES (%s, %s, %s) AS new"
            " ON DUPLICATE KEY UPDATE PRN_FILE_NAME = new.PRN_FILE_NAME, LOT_SIZE = new.LOT_SIZE",
            (part_number, settings.template, settings.lot_size),
        )
