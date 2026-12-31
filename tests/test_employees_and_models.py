import base64
import hashlib

import pytest

from eol_tester import db as database
from eol_tester.data.employees import Employee, Employees
from eol_tester.data.models import Models
from eol_tester.domain import LotSettings, Model, SensorLabel, Spec
from eol_tester.security import hash_password, verify_password


def sample_model(part="CBL-100", alc="A1"):
    return Model(
        part_number=part,
        model_name="Shift cable",
        alc_code=alc,
        plc_address="M0100",
        specs=[Spec("P1", "Conduit", "mm", -1, 1, -0.5, 0.5), Spec("L1", "Pull", "kgf", 9, 21, 10, 20)],
        sensors=[SensorLabel("L0", "CLAMPED", "OPEN", 100, 50)],
    )


def test_passwords_verify_and_are_salted():
    first, second = hash_password("s3cret"), hash_password("s3cret")
    assert first != second
    assert verify_password("s3cret", first)
    assert not verify_password("wrong", first)


def test_hashes_from_the_csharp_application_still_work():
    salt = b"\x01\x02\x03\x04\x05"
    stored = base64.b64encode(hashlib.sha512(b"oldpass" + salt).digest() + salt).decode()
    assert verify_password("oldpass", stored)
    assert not verify_password("other", stored)
    assert not verify_password("oldpass", "not base64!")


def test_employee_lifecycle(db):
    employees = Employees(db)
    employees.add(Employee("E1", "Asha"), "first")
    assert employees.check_password("E1", "first")
    assert employees.registered_number("e1") == "E1" and employees.registered_number("E2") is None

    employees.update(Employee("E1", "Asha R", department="QA"))
    assert employees.check_password("E1", "first"), "editing details must not change the password"
    assert employees.active()[0].department == "QA"

    employees.update(Employee("E1", "Asha R"), "second")
    assert not employees.check_password("E1", "first")
    assert employees.check_password("E1", "second")

    employees.deactivate("E1")
    assert employees.active() == []
    assert not employees.check_password("E1", "second")
    assert employees.registered_number("E1") is None
    assert employees.exists("E1")


def test_a_model_is_saved_and_edited_with_its_details(db):
    models = Models(db)
    models.add(sample_model(), "E1")

    loaded = models.by_alc_code("A1")
    assert [spec.device for spec in loaded.specs] == ["L1", "P1"]
    assert loaded.sensors[0].on_text == "CLAMPED"

    loaded.model_name = "Select cable"
    loaded.specs = loaded.specs[:1]
    models.update(loaded, "E2")
    again = models.by_part_number("CBL-100")
    assert (again.model_name, len(again.specs), len(again.sensors)) == ("Select cable", 1, 1)


def test_a_failed_save_leaves_nothing_behind(db):
    models = Models(db)
    broken = sample_model()
    broken.specs.append(broken.specs[0])  # the same device twice
    with pytest.raises(database.Error):
        models.add(broken, "E1")
    assert models.part_numbers() == []


def test_deleted_models_cannot_be_scanned_but_keep_their_identity(db):
    models = Models(db)
    models.add(sample_model(), "E1")
    models.deactivate("CBL-100", "E1")
    assert models.by_alc_code("A1") is None
    assert models.active() == []
    assert models.is_taken("CBL-100", "ZZ")
    assert models.is_taken("ZZ", "A1")


def test_lot_settings_are_inserted_then_replaced(db):
    models = Models(db)
    assert models.lot_settings("CBL-100") is None
    models.save_lot_settings("CBL-100", LotSettings("lot.prn", 50))
    models.save_lot_settings("CBL-100", LotSettings("lot2.prn", 25))
    assert models.lot_settings("CBL-100") == LotSettings("lot2.prn", 25)
