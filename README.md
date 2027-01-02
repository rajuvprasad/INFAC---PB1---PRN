# EOL (End of Line) Tester

Tests finished control cables at the end of the production line. It reads load cells and length
sensors over serial ports, follows a PLC over Modbus RTU, judges each cable against the limits of
its part, checks it with up to two cameras, prints and checks the cable label, groups good cables into
lots, and stores every result in MySQL.

Written in Python with tkinter. The earlier C# / Access version is on the
[`csharp-legacy`](../../tree/csharp-legacy) branch.

## Try it without hardware

```
python main.py demo
```

This opens the full application with a simulated machine, sample parts and its own database
(the configured name plus `_demo`). Log in as `demo` / `demo`. In **Test**, enter employee code
`1234` and ALC code `A1`, then click **START** or use the *Simulate* buttons. The last cable of a part must be a bad
one; that is how the machine is validated. Labels are written to `demo/simulated_prints` instead of
a printer.

The demo still needs MySQL and steps 1 to 3 below. The MySQL user also needs access to the
`_demo` database.

## Installation

You need Python 3.12 or newer with tkinter, and MySQL 8.0.19 or newer. MariaDB does not work.

1. Install the packages:

   ```
   python -m venv .venv
   .venv\Scripts\activate          (macOS and Linux: source .venv/bin/activate)
   pip install -r requirements.txt
   ```

2. Create a MySQL user, as a MySQL administrator:

   ```sql
   CREATE USER 'eol_tester'@'localhost' IDENTIFIED BY 'choose-a-password';
   GRANT ALL ON eol_tester.* TO 'eol_tester'@'localhost';
   GRANT ALL ON eol_tester_demo.* TO 'eol_tester'@'localhost';   -- only for the demo
   ```

3. Fill in the MySQL settings at the top of `db.py`: `HOST`, `PORT`, `USER`, `PASSWORD` and `DATABASE`.

   **`db.py` is in Git, so never commit it with a real password.** The safe way is to leave `PASSWORD`
   empty and set the environment variable `EOL_DB_PASSWORD` instead. On Windows, run
   `setx EOL_DB_PASSWORD "your-password"` once and open a new terminal.

4. Create the tables and the first login:

   ```
   python db.py
   python main.py create-admin
   ```

   To take over the data of the C# application, run the [import](#importing-the-access-data) right
   after `db.py`. It brings the old employees, so `create-admin` is not needed.

5. Fill in the [station files](#station-files).

   For a first try on the machine, `python seed.py` adds one part with ALC code `TEST1`, and lists what
   the station still needs before it can be tested. It has all eight specifications, L1 to L4 and P1 to
   P4, and a cable passes only if every one does: take out what the machine does not measure. Its limits
   are only examples: change them at the top of `seed.py` first. Delete the part in **Model settings**
   afterwards.

6. Start with `python main.py`. The main menu is a window, the other pages fill the screen; F11
   switches between the two. In **Admin**, set the machine ID and both archive folders; testing stays
   locked until then. Set the ports in **Port settings**, the parts in **Model settings**, and the lot
   size of each part in **Lot labels**. For a station with cameras, see [Cameras](#cameras).

**When updating an existing installation**, run `pip install -r requirements.txt` and `python db.py`
again. This adds what is new and keeps all data. The `[database]` section of `config.ini` is no longer
used: if yours has one, first copy its values to `db.py` as in step 3.

## Station files

These files in `station_files/` describe the machine. The repository has the files of the C# project,
and most of those are empty. **Copy the real ones from the station PC**, including the `.prn` label
templates. Lists are separated by commas. PLC addresses are hexadecimal after the letter, such as
`M0800`.

| File | Content |
| --- | --- |
| `EmployeeCodes.txt` | Codes that may operate the machine, besides the employees registered in **Admin** |
| `InputSensors.txt` | Optional: PLC inputs of the fixture sensors, in the order of the 16 sensor labels. Leave it empty on a machine without them. Where a [camera](#cameras) checks the part, its checks take their place |
| `ProcessStatus.txt` | 11 coils: auto, home, 1st pull OK, 1st pull NG, 2nd pull OK, 2nd pull NG, result OK, result NG, camera OK, camera NG, camera on. A cable is judged when the 2nd pull is OK or NG, with the lengths the sensor then sends |
| `ProgramSelectionInPLC.txt` | Coils that select a part's program; each part uses one |
| `MachineOnPLCCoilAddress.txt` | Coil that is on during a test session |
| `AlertOnPLCCoilAddress.txt` | Coil switched on when the wrong label was scanned |
| `AlertOnNoLabelScan.txt` | Coil switched on when no label was scanned |
| `partlabels.txt` | Optional: 16 different names of 3 characters for the sensor labels |
| `BarcodePrintFileNames.txt` | Cable label templates to choose from; `NO_BARCODE_PRINT_FILE` means no label |
| `LotLabelPrintFileNames.txt` | Lot label templates to choose from |
| `EOL_LOG_BOOK_STARTING_ENTRY.prn`, `EOL_LOG_BOOK_ENDING_ENTRY.prn` | Log book labels printed at the start and end of a session |
| `PushButtonPLCAddress.txt` | The machine's start button, `M00C`. **START** in **Test** switches this coil on for half a second. With [cameras](#cameras), the pictures are taken when it goes on. An input such as `P0007` works for the pictures only, and then there is no **START** |
| `VisionResultPLCAddress.txt` | Optional, for [cameras](#cameras): two coils that are switched on when the cameras say OK and NG, such as `M0088,M0089` |

Templates are sent to the printer as they are, after these placeholders are filled in:

- **Cable label:** `@partNumber@ @modelName@ @alcCode@ @vendorCode@ @eoNumber@ @specialData@
  @initialID@ @supplierSection@ @lotNo@ @traceabilityCode@ @machineID@ @machineID_NoAlphabet@
  @L1MaxValue@` to `@L4MaxValue@`, `@P01Value@` to `@P04Value@`, `@ddMMyy@ @HH:mm:ss@`
- **Lot label:** `@PartNumber@ @ModelName@ @LotSerial@ @LotNumber@ @LotSize@ @StartTrace@ @EndTrace@
  @EmployeeCode@ @WorkDate@ @PrintTime@`
- **Log book:** `@partNumber@ @alcCode@ @ddMMyy@ @HH:mm:ss@`

`demo/station_files` is a complete example.

## Cameras

Up to two USB cameras can check every cable. They are off until they are switched on in **Vision
settings**; a station without cameras does not need any of this.

1. In **Vision settings**, press **Configure…** for each camera and choose its device, size and picture
   settings. Two cameras are called camera 1 and 2 here, whatever number Windows gives them.
2. Teach the checks each part needs. A camera only runs the checks that were taught for the part:

   | Check | What it looks at |
   | --- | --- |
   | Stripes | Colour of the cable, and the number, colour and spacing of the painted stripes |
   | Object | That the taught object is there, by comparing pictures |
   | Optical measurement | A, from the tip of the cap to the foam, and B, the length of the foam, in mm; also the colour of the cap. Calibrate the camera first |

3. Try each one with **Run Test**, with a good and a bad cable.
4. Tick **Camera 1 checks the parts**, and the same for camera 2.

A cable passes when its measured values are within the limits *and* no camera says NG or ERROR. ERROR
means that the picture could not be judged. The known bad cable at the end of a part is
not checked.

**Instead of sensors.** Where a camera checks the part, the sensors of the fixture are not read. The test
screen shows the camera checks on the picture of the part, in place of the sensor labels. A part that no
camera checks still shows its sensor labels, if it has any and `InputSensors.txt` is filled in.

**When the pictures are taken.** Each camera takes one picture of a cable, and all its checks judge that
one. With `PushButtonPLCAddress.txt` it is taken when the operator presses the start button, so the cable
can be taken out as soon as the machine is done. If the cameras then find no cable, nothing is saved.
Without the file, it is taken when the lengths arrive, and the message bar asks the operator to leave the
cable in place.

**Signal to the PLC.** Nothing is sent unless `VisionResultPLCAddress.txt` exists. Then the first coil is
on after OK and the second after NG or ERROR, until the cable is finished. The PLC program has to be made
for it: check with the PLC programmer that both coils are free.

**Files.** Everything is kept in `vision_data/` beside `config.ini`, and Git ignores it: the settings, the
taught parts (`vision_models/`), and the pictures of the last 30 days (`vision_captures/`). Back it up
together with `config.ini`. The formats are those of the EOL_TESTER application, so its
`vision_config.json`, `camera_cfg.ini` and `vision_models/` can be copied here. A smaller picture
of every cable is stored with its result in MySQL. **Work data** shows it in the frames of camera 1 and
camera 2.

## Importing the Access data

On a Windows PC that has the Microsoft Access Database Engine:

```
pip install pyodbc
python db.py
python main.py import-access C:\path\to\eol.accdb
```

It asks for the password of the Access file. Employees keep their passwords. The import only works
on an empty database and copies everything or nothing. If MySQL cannot take some rows, it lists them;
fix them in Access, or add `--skip-rejected` to import the rest.

Work on a copy of the file, and import between production days so that serial numbers continue
correctly.

## How a session runs

1. The operator enters an employee code and scans the ALC code. The part's program is selected in the PLC.
2. The log book start label is printed. Production starts when the operator has confirmed it, without
   testing a known bad cable first.
3. For each cable, the peak load and the lengths are compared with the part's limits. A value that is
   missing or unreadable fails the cable, and so does a [camera](#cameras) that finds something wrong.
   The terminal the application was started from then shows a log of the test: what the PLC did and when,
   what each sensor sent, and why a value is *unreadable*.
4. A good cable is stored, gets a trace code and a printed label, and waits for the label to be
   scanned. The scan is recorded as `OK`, `NG` (wrong label) or `***` (not scanned).
   The tick beside **Printed label scan** switches it off or on, after a login; it is then recorded as `OFF`.
5. When the lot size is reached, a lot label is printed. Leaving the screen, or midnight, closes a partial lot.
6. The yellow button for the next model ends the work on a part: a known bad cable must be rejected,
   then the partial lot is closed, the log book end label is printed, and the next employee code and
   ALC code can be entered.
   Leaving the screen also closes the lot and prints the end label, without that last check. If no cable
   was tested, both ways go straight back, without a check or an end label.

The [user manual](eol_tester/assets/manual.md) explains this for operators. The application shows it under
**User manual**.

## Old records

- At start-up, once a day: if anything is older than 120 days, a copy of all records older than 90 days
  goes to both archive folders. Nothing is deleted.
- **Work data > Archive** writes records older than 60, 90 or 120 days to `Desktop/Archive Data` and
  then deletes them from the database. If the file cannot be written, nothing is deleted. The camera
  pictures stored with those records are deleted too; they are not part of the file.

## Login history and home picture

The picture chosen for the main menu in **App settings** is copied to `home_picture.jpg` beside
`config.ini`, and Git ignores it. Delete the file to get the original back.

**App settings** also shows who logged in, who was refused, and what was changed or tested. It is stored in
`TBL_OPERATOR_LOG`, the table of EOL_TESTER, and never holds a password. A database without the table gets
it with the first entry. Nothing is deleted from it.

## Development

```
pip install -r requirements-dev.txt
EOL_TEST_DB=user:password@127.0.0.1:3306 pytest
```

The database tests create and drop their own database, so that user must be allowed to do so. They are
skipped without `EOL_TEST_DB`. The
screen tests open real windows and are skipped without a display.

| Path | Content |
| --- | --- |
| `eol_tester/ui/` | Screens |
| `eol_tester/engine.py` | The test cycle; runs in the background and sends events to the screen |
| `eol_tester/lots.py`, `labels.py`, `printing.py` | Lots, label contents, printers |
| `eol_tester/hardware/` | Serial devices, PLC and the simulator |
| `eol_tester/vision/` | The cameras and their checks; `inspection.py` runs them for the test cycle |
| `db.py` | The MySQL settings; creates the database |
| `seed.py` | Adds one part for testing |
| `eol_tester/data/`, `eol_tester/db.py`, `schema.sql` | MySQL access and tables |
