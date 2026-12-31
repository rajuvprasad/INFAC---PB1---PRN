from __future__ import annotations

import copy
from tkinter import filedialog, messagebox, ttk

from ..domain import DEVICES, Model, SensorLabel, Spec
from ..station_files import SENSOR_LABEL_COUNT, StationFileError, parse_address
from .app import App, PageBar, Screen
from .login import ask_login
from .part_picture import PartPicture, default_position
from .widgets import Card, Column, Table, confirm, labelled, set_enabled

TEXT_FIELDS = (
    # attribute, caption, maximum length
    ("part_number", "Part number *", 16),
    ("model_name", "Model & part name *", 32),
    ("alc_code", "ALC code *", 8),
    ("vendor_code", "Vendor code", 16),
    ("eo_number", "EO number", 16),
    ("special_data", "Special data", 16),
    ("initial_id", "Initial ID", 16),
    ("supplier_section", "Supplier section", 16),
)
LIMITS = ("master_min", "master_max", "normal_min", "normal_max")


class ModelSettingsScreen(Screen):
    title = "Model settings"

    def __init__(self, app: App):
        super().__init__(app)
        self._user = ""
        self._models: list[Model] = []
        self._existing: Model | None = None  # the part being edited; None for a new one
        self._specs: list[Spec] = []
        self._sensors: list[SensorLabel] = []
        self._loaded: Model | None = None  # the part as it was shown first, to notice changes
        self._shown_spec: dict[str, str] = {}  # the same for the fields of one specification

    def on_show(self) -> None:
        user = ask_login(self, self.context.employees, "to change the parts")
        if user is None:
            self.app.after_idle(self.app.show_home)
            return
        self._user = user
        self._build()
        self._refresh()
        self._edit(None)

    def can_leave(self) -> bool:
        return self._may_discard()

    # ----- layout -----

    def _build(self) -> None:
        bar = PageBar(self)
        self._heading = ttk.Label(bar, style="Heading.TLabel")
        self._heading.pack(side="left", padx=18)
        self._delete_button = ttk.Button(bar, text="Delete part", command=self._delete)
        self._save_button = ttk.Button(bar, text="Save part", style="Primary.TButton", command=self._save)
        self._save_button.pack(side="right", padx=(6, 0))
        self._delete_button.pack(side="right", padx=(6, 0))
        ttk.Button(bar, text="New part", command=self._new).pack(side="right")

        body = ttk.Frame(self)
        body.pack(fill="both", expand=True)
        body.columnconfigure(1, weight=1)
        body.rowconfigure(0, weight=1)
        self._parts_table = Table(
            body,
            [
                Column("alc_code", "ALC", 60),
                Column("part_number", "PART NUMBER", 120),
                Column("model_name", "NAME", 170, "w"),
            ],
            on_select=self._choose,
            empty="No parts yet",
        )
        self._parts_table.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        tabs = ttk.Notebook(body)
        tabs.grid(row=0, column=1, sticky="nsew")
        page = ttk.Frame(tabs, padding=(0, 12, 0, 0))
        self._build_details(page)
        tabs.add(page, text="Part details")
        for caption, note, build in (
            ("Specifications", "A cable passes when every value is within the normal limits.", self._build_specs),
            ("Sensor labels", "Drag the labels to their place on the picture.", self._build_sensors),
        ):
            page = ttk.Frame(tabs, padding=(0, 12, 0, 0))
            card = Card(page, caption, note)
            card.pack(fill="both", expand=True)
            build(card.body)
            tabs.add(page, text=caption)

    def _build_details(self, page: ttk.Frame) -> None:
        page.columnconfigure((0, 1), weight=1, uniform="half")
        page.rowconfigure(1, weight=1)
        card = Card(page, "Part", "* must be filled in")
        card.grid(row=0, column=0, rowspan=2, sticky="nsew", padx=(0, 12))
        part = card.body
        part.columnconfigure(1, weight=1)
        self._entries: dict[str, ttk.Entry] = {}
        for row, (key, caption, length) in enumerate(TEXT_FIELDS):
            labelled(part, caption, row)
            check = (self.register(lambda text, n=length: len(text) <= n), "%P")
            entry = ttk.Entry(part, width=20, validate="key", validatecommand=check)
            entry.grid(row=row, column=1, sticky="ew")
            self._entries[key] = entry

        card = Card(page, "Machine and label")
        card.grid(row=0, column=1, sticky="nsew", pady=(0, 12))
        machine = card.body
        machine.columnconfigure(1, weight=1)
        labelled(machine, "PLC address *", 0)
        self._plc_address = ttk.Combobox(machine, state="readonly", width=18)
        self._plc_address.grid(row=0, column=1, sticky="ew")
        labelled(machine, "Cable label template *", 1)
        self._template = ttk.Combobox(machine, state="readonly", width=18)
        self._template.grid(row=1, column=1, sticky="ew")
        self._file_note = ttk.Label(machine, style="Card.Muted.TLabel", font="EolSmall")
        self._file_note.grid(row=2, column=0, columnspan=2, sticky="w", padx=8)

        card = Card(page, "Picture *")
        card.grid(row=1, column=1, sticky="nsew")
        ttk.Button(card.head, text="Browse…", command=self._pick_image).pack(side="right")
        self._image_path = ttk.Entry(card.body)
        self._image_path.state(["readonly"])
        self._image_path.pack(side="bottom", fill="x", pady=(8, 0))
        self._preview = PartPicture(card.body)
        self._preview.configure(width=260, height=90)
        self._preview.pack(fill="both", expand=True)

    def _build_specs(self, page: ttk.Frame) -> None:
        form = ttk.Frame(page, style="Body.TFrame")
        form.pack(fill="x", pady=(0, 10))
        self._spec_entries: dict[str, ttk.Entry | ttk.Combobox] = {}
        captions = ("Device", "Description", "Unit", "Master min", "Master max", "Normal min", "Normal max")
        keys = ("device", "description", "unit", *LIMITS)
        for column, (key, caption) in enumerate(zip(keys, captions)):
            ttk.Label(form, text=caption, style="Card.Muted.TLabel").grid(row=0, column=column, sticky="w", padx=3)
            if key == "device":
                field = ttk.Combobox(form, values=DEVICES, width=5, state="readonly")
            else:
                field = ttk.Entry(form, width=22 if key == "description" else 9)
            field.grid(row=1, column=column, padx=3)
            self._spec_entries[key] = field
        actions = ttk.Frame(page, style="Body.TFrame")
        actions.pack(fill="x", pady=(0, 10))
        ttk.Button(actions, text="Add / replace", command=self._put_spec).pack(side="left", padx=3)
        self._remove_spec_button = ttk.Button(actions, text="Remove", command=self._remove_spec)
        self._remove_spec_button.pack(side="left", padx=3)
        ttk.Label(
            actions,
            text="L1 - L4 are peak loads, P1 - P4 are lengths.",
            style="Card.Muted.TLabel",
        ).pack(side="left", padx=10)
        self._spec_table = Table(
            page,
            [Column("device", "DEVICE", 70), Column("description", "DESCRIPTION", 200, "w"), Column("unit", "UNIT", 60)]
            + [Column(key, key.replace("_", " ").upper(), 100) for key in LIMITS],
            height=8,
            on_select=self._load_spec,
            empty="Nothing is measured yet.\nFill in the fields above and click Add / replace.",
        )
        self._spec_table.pack(fill="both", expand=True)

    def _build_sensors(self, page: ttk.Frame) -> None:
        page.columnconfigure(0, weight=1)
        page.rowconfigure(0, weight=3)
        page.rowconfigure(2, weight=2)
        self._picture = PartPicture(page, on_move=lambda *_: None)
        self._picture.grid(row=0, column=0, sticky="nsew")
        form = ttk.Frame(page, style="Body.TFrame")
        form.grid(row=1, column=0, sticky="ew", pady=8)
        ttk.Button(form, text="Reset all", command=self._reset_sensors).pack(side="right", padx=(8, 0))
        self._sensor_name = ttk.Label(form, style="Card.Bold.TLabel", width=5)
        self._sensor_name.pack(side="left")
        self._sensor_texts = {}
        for key, caption in (("on_text", "Text when ON"), ("off_text", "Text when OFF")):
            ttk.Label(form, text=caption, style="Card.Muted.TLabel").pack(side="left", padx=(8, 4))
            entry = ttk.Entry(form, width=16)
            entry.bind("<KeyRelease>", lambda _: self._change_sensor())
            entry.pack(side="left")
            self._sensor_texts[key] = entry
        self._sensor_table = Table(
            page,
            [Column("name", "LABEL", 80), Column("on_text", "ON STATUS", 200), Column("off_text", "OFF STATUS", 200)],
            height=5,
            on_select=self._load_sensor,
        )
        self._sensor_table.grid(row=2, column=0, sticky="nsew")

    # ----- loading -----

    def _refresh(self) -> None:
        self._models = self.context.models.active()
        self._parts_table.show([vars(model) for model in self._models])

    def _choose(self, index: int) -> None:
        model = self._models[index]
        if self._existing and model.part_number == self._existing.part_number:
            return
        if self._may_discard():
            self._edit(model)
        else:
            self._select_existing()

    def _new(self) -> None:
        if self._may_discard():
            self._edit(None)

    def _select_existing(self) -> None:
        """Mark the part that is still being edited."""
        for row, model in zip(self._parts_table.tree.get_children(), self._models):
            if self._existing and model.part_number == self._existing.part_number:
                self._parts_table.tree.selection_set(row)
                return
        self._parts_table.clear_selection()

    def _may_discard(self) -> bool:
        """True if nothing would be lost, or the user does not mind."""
        if self._loaded is None or (self._entered() == self._loaded and not self._has_typed_spec):
            return True
        what = f"The changes to part {self._existing.part_number} are" if self._existing else "The new part is"
        return confirm("Model settings", f"{what} not saved yet.\n\nDo you want to go on without saving?", parent=self)

    def _edit(self, model: Model | None) -> None:
        if model:
            model = self.context.models.by_part_number(model.part_number)
        else:
            self._parts_table.clear_selection()
        self._existing = model
        shown = model or Model("", "", "")
        self._heading.configure(text=f"Editing {model.part_number}" if model else "New part")
        set_enabled([self._delete_button], model is not None)

        for key, entry in self._entries.items():
            entry.state(["!disabled"])
            entry.delete(0, "end")
            entry.insert(0, getattr(shown, key))
        # These two identify the part in every stored record.
        set_enabled([self._entries["part_number"], self._entries["alc_code"]], model is None)
        self._load_choices(shown)
        self._show_image_path(shown.image_path)

        self._specs = list(shown.specs)
        self._show_specs()
        by_id = {sensor.label_id: sensor for sensor in shown.sensors}
        self._sensors = [by_id.get(new.label_id, new) for new in self._new_sensors()]
        self._show_sensors()
        self._sensor_table.tree.selection_set(self._sensor_table.tree.get_children()[0])
        self._loaded = copy.deepcopy(self._entered())  # the labels are changed in place

    def _load_choices(self, model: Model) -> None:
        notes = []
        try:
            in_use = {other.plc_address for other in self._models if other.part_number != model.part_number}
            addresses = [a for a in self.context.files.plc_programs() if a not in in_use]
        except StationFileError as error:
            addresses = []
            notes.append(f"{error}.")
        try:
            templates = self.context.files.label_templates()
        except StationFileError as error:
            templates = []
            notes.append(f"{error}.")
        for field, value, choices in (
            (self._plc_address, model.plc_address, addresses),
            (self._template, model.label_template, templates),
        ):
            field.configure(values=choices if value in choices or not value else [value, *choices])
            field.set(value)
        self._file_note.configure(text="\n".join(notes))
        try:
            self._sensor_names = self.context.files.sensor_names()
        except StationFileError:
            self._sensor_names = [f"L{n}" for n in range(SENSOR_LABEL_COUNT)]

    # ----- editing -----

    def _pick_image(self) -> None:
        path = filedialog.askopenfilename(
            parent=self, filetypes=[("Pictures", "*.png *.jpg *.jpeg *.bmp *.gif"), ("All files", "*")]
        )
        if path:
            self._show_image_path(path)

    def _show_image_path(self, path: str) -> None:
        self._image_path.state(["!readonly"])
        self._image_path.delete(0, "end")
        self._image_path.insert(0, path)
        self._image_path.state(["readonly"])
        self._picture.set_image(path)
        self._preview.set_image(path)

    def _show_specs(self) -> None:
        self._specs.sort(key=lambda spec: DEVICES.index(spec.device))
        self._spec_table.show([vars(spec) for spec in self._specs])
        set_enabled([self._remove_spec_button], False)
        for field in self._spec_entries.values():
            field.set("") if isinstance(field, ttk.Combobox) else field.delete(0, "end")
        self._shown_spec = self._typed_spec()

    def _typed_spec(self) -> dict[str, str]:
        return {key: field.get().strip() for key, field in self._spec_entries.items()}

    @property
    def _has_typed_spec(self) -> bool:
        """Something was typed that is not in the list yet."""
        return self._typed_spec() != self._shown_spec

    def _load_spec(self, index: int) -> None:
        for key, field in self._spec_entries.items():
            value = getattr(self._specs[index], key)
            if isinstance(field, ttk.Combobox):
                field.set(value)
            else:
                field.delete(0, "end")
                field.insert(0, f"{value:g}" if key in LIMITS else value)
        set_enabled([self._remove_spec_button], True)
        self._shown_spec = self._typed_spec()

    def _put_spec(self) -> None:
        values = self._typed_spec()
        if not all(values.values()):
            messagebox.showwarning("Specification", "Fill in every field of the specification.", parent=self)
            return
        try:
            limits = {key: float(values[key]) for key in LIMITS}
        except ValueError:
            messagebox.showwarning("Specification", "The limits must be numbers.", parent=self)
            return
        if limits["master_min"] > limits["master_max"] or limits["normal_min"] > limits["normal_max"]:
            messagebox.showwarning("Specification", "A minimum is above its maximum.", parent=self)
            return
        self._specs = [spec for spec in self._specs if spec.device != values["device"]]
        self._specs.append(Spec(values["device"], values["description"], values["unit"], **limits))
        self._show_specs()

    def _remove_spec(self) -> None:
        del self._specs[self._spec_table.selected_index]
        self._show_specs()

    def _show_sensors(self) -> None:
        self._sensor_table.show(
            {"name": name, **vars(sensor)} for name, sensor in zip(self._sensor_names, self._sensors)
        )
        self._picture.set_labels(self._sensors)

    def _new_sensors(self) -> list[SensorLabel]:
        positions = map(default_position, range(SENSOR_LABEL_COUNT))
        return [SensorLabel(f"L{index}", x=x, y=y) for index, (x, y) in enumerate(positions)]

    def _reset_sensors(self) -> None:
        if confirm("Reset sensor labels", "Clear the texts and positions of all 16 labels?", parent=self):
            self._sensors = self._new_sensors()
            self._show_sensors()
            self._sensor_table.tree.selection_set(self._sensor_table.tree.get_children()[0])

    def _load_sensor(self, index: int) -> None:
        self._sensor_name.configure(text=self._sensor_names[index])
        for key, entry in self._sensor_texts.items():
            entry.delete(0, "end")
            entry.insert(0, getattr(self._sensors[index], key))

    def _change_sensor(self) -> None:
        index = self._sensor_table.selected_index
        if index is None:
            return
        sensor = self._sensors[index]
        for key, entry in self._sensor_texts.items():
            setattr(sensor, key, entry.get().strip())
        tree = self._sensor_table.tree
        tree.item(tree.selection()[0], values=(self._sensor_names[index], sensor.on_text, sensor.off_text))
        self._picture.set_labels(self._sensors)

    # ----- saving -----

    def _entered(self) -> Model:
        texts = {key: entry.get().strip() for key, entry in self._entries.items()}
        return Model(
            **texts,
            plc_address=self._plc_address.get(),
            label_template=self._template.get(),
            image_path=self._image_path.get(),
            specs=self._specs,
            sensors=self._sensors,
        )

    def _entered_model(self) -> Model | None:
        """What was entered, if it is complete."""
        model = self._entered()
        required = ("part_number", "model_name", "alc_code", "plc_address", "label_template", "image_path")
        problem = None
        if not all(getattr(model, key) for key in required):
            problem = "Fill in every field marked with * in Part details."
        elif not model.specs:
            problem = "Add at least one specification."
        elif not any(sensor.is_used for sensor in model.sensors):
            problem = "Give at least one sensor label a text in Sensor labels."
        else:
            try:
                parse_address(model.plc_address)
            except StationFileError as error:
                problem = f"{error}."
        if problem:
            messagebox.showwarning("Save part", problem, parent=self)
            return None
        return model

    def _changes(self, new: Model) -> list[str]:
        """What saving alters in the part being edited, in words."""
        old, changes = self._loaded, []
        captions = {key: caption.rstrip(" *") for key, caption, _ in TEXT_FIELDS}
        captions |= {"plc_address": "PLC address", "label_template": "Cable label template", "image_path": "Picture"}
        for key, caption in captions.items():
            before, after = getattr(old, key), getattr(new, key)
            if before != after:
                changes.append(f"{caption}: {before or 'empty'} → {after or 'empty'}")
        old_specs, new_specs = ({spec.device: spec for spec in model.specs} for model in (old, new))
        for device in DEVICES:
            before, after = old_specs.get(device), new_specs.get(device)
            if before == after:
                continue
            limits = [f"{s.normal_min:g} to {s.normal_max:g} {s.unit}" if s else "not tested" for s in (before, after)]
            same = limits[0] == limits[1]
            changes.append(f"{device}: " + ("description or master limits" if same else " → ".join(limits)))
        if old.sensors != new.sensors:
            changes.append("Sensor labels")
        return changes

    def _save(self) -> None:
        model = self._entered_model()
        if model is None:
            return
        if self._has_typed_spec and not confirm(
            "Save part",
            "The specification you typed is not in the list yet: click Add / replace first.\n\n"
            "Do you want to save the part without it?",
            parent=self,
        ):
            return
        if self._existing:
            changes = self._changes(model)
            if changes and not confirm(
                "Save part",
                f"Do you want to change part {model.part_number}?\n\n" + "\n".join(changes)
                + "\n\nThis applies to every cable of this part tested from now on.",
                parent=self,
            ):
                return
            self.context.models.update(model, self._user)
            if changes:
                self._record("PART_CHANGED", model.part_number, ", ".join(changes))
        elif self.context.models.is_taken(model.part_number, model.alc_code):
            messagebox.showwarning(
                "Save part", "This part number or ALC code already exists in the database.", parent=self
            )
            return
        else:
            self.context.models.add(model, self._user)
            self._record("PART_ADDED", model.part_number, f"{model.model_name}, ALC {model.alc_code}")
        if self.context.models.lot_settings(model.part_number) is None:
            note = "\n\nBefore testing it, set its lot size in Lot Labels."
        else:
            note = ""
        messagebox.showinfo("Save part", f"Part {model.part_number} is saved.{note}", parent=self)
        self._refresh()
        self._edit(None)

    def _record(self, action: str, part: str, description: str) -> None:
        self.context.actions.add(action, description, employee=self._user, part=part)

    def _delete(self) -> None:
        part = self._existing.part_number
        if confirm(
            "Delete part",
            f"Do you really want to delete part {part}?\n\nIt can no longer be tested. Its test records are kept.",
            parent=self,
        ):
            self.context.models.deactivate(part, self._user)
            self._record("PART_DELETED", part, self._existing.model_name)
            self._refresh()
            self._edit(None)
