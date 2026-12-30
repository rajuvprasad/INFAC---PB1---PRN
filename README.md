# EOL (End of Line) Tester

Tests finished control cables at the end of the production line. It reads load cells and length
sensors over serial ports, follows a PLC over Modbus RTU, judges each cable against the limits of
its part, prints and checks the cable label, groups good cables into lots, and stores every result
in MySQL.

Written in Python with tkinter. The earlier C# / Access version is on the
[`csharp-legacy`](../../tree/csharp-legacy) branch.

## Try it without hardware

```
python -m eol_tester demo
```

This opens the full application with a simulated machine, sample parts and its own database
(the configured name plus `_demo`). Log in as `demo` / `demo`. In **Test**, enter employee code
`1234` and ALC code `A1`, then use the *Simulate* buttons. The first cable of a session must be a bad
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

3. Copy `config.example.ini` to `config.ini` and fill in the `[database]` section. The password can
   also come from the environment variable `EOL_DB_PASSWORD`. Git ignores `config.ini`.

4. Create the tables and the first login:

   ```
   python db.py
   python -m eol_tester create-admin
   ```

   To take over the data of the C# application, run the [import](#importing-the-access-data) right
   after `db.py`. It brings the old employees, so `create-admin` is not needed.

5. Fill in the [station files](#station-files).

6. Start with `python -m eol_tester`. In **Admin**, set the machine ID and both archive folders;
   testing stays locked until then. Set the ports in **Port settings**, the parts in **Model
   settings**, and the lot size of each part in **Lot labels**.

## Station files

These files in `station_files/` describe the machine. The repository has the files of the C# project,
and most of those are empty. **Copy the real ones from the station PC**, including the `.prn` label
templates. Lists are separated by commas. PLC addresses are hexadecimal after the letter, such as
`M0800`.

| File | Content |
| --- | --- |
| `EmployeeCodes.txt` | Codes that may operate the machine |
| `InputSensors.txt` | PLC inputs of the fixture sensors, in the order of the 16 sensor labels |
| `ProcessStatus.txt` | 11 coils: auto, home, 1st pull OK, 1st pull NG, 2nd pull OK, 2nd pull NG, result OK, result NG, camera OK, camera NG, camera on |
| `ProgramSelectionInPLC.txt` | Coils that select a part's program; each part uses one |
| `MachineOnPLCCoilAddress.txt` | Coil that is on during a test session |
| `AlertOnPLCCoilAddress.txt` | Coil switched on when the wrong label was scanned |
| `AlertOnNoLabelScan.txt` | Coil switched on when no label was scanned |
| `partlabels.txt` | 16 different names of 3 characters for the sensor labels |
| `BarcodePrintFileNames.txt` | Cable label templates to choose from; `NO_BARCODE_PRINT_FILE` means no label |
| `LotLabelPrintFileNames.txt` | Lot label templates to choose from |
| `EOL_LOG_BOOK_STARTING_ENTRY.prn`, `EOL_LOG_BOOK_ENDING_ENTRY.prn` | Log book labels printed at the start and end of a session |

Templates are sent to the printer as they are, after these placeholders are filled in:

- **Cable label:** `@partNumber@ @modelName@ @alcCode@ @vendorCode@ @eoNumber@ @specialData@
  @initialID@ @supplierSection@ @lotNo@ @traceabilityCode@ @machineID@ @machineID_NoAlphabet@
  @L1MaxValue@` to `@L4MaxValue@`, `@P01Value@` to `@P04Value@`, `@ddMMyy@ @HH:mm:ss@`
- **Lot label:** `@PartNumber@ @ModelName@ @LotSerial@ @LotNumber@ @LotSize@ @StartTrace@ @EndTrace@
  @EmployeeCode@ @WorkDate@ @PrintTime@`
- **Log book:** `@partNumber@ @alcCode@ @ddMMyy@ @HH:mm:ss@`

`demo/station_files` is a complete example.

## Importing the Access data

On a Windows PC that has the Microsoft Access Database Engine:

```
pip install pyodbc
python db.py
python -m eol_tester import-access C:\path\to\eol.accdb
```

It asks for the password of the Access file. Employees keep their passwords. The import only works
on an empty database and copies everything or nothing. If MySQL cannot take some rows, it lists them;
fix them in Access, or add `--skip-rejected` to import the rest.

Work on a copy of the file, and import between production days so that serial numbers continue
correctly.

## How a session runs

1. The operator enters an employee code and scans the ALC code. The part's program is selected in the PLC.
2. A known bad cable is tested first. Production starts only after the machine rejects it. The log book
   start label is printed.
3. For each cable, the peak load and the lengths are compared with the part's limits. A value that is
   missing or unreadable fails the cable.
4. A good cable is stored, gets a trace code and a printed label, and waits for the label to be
   scanned. The scan is recorded as `OK`, `NG` (wrong label) or `***` (not scanned).
5. When the lot size is reached, a lot label is printed. Leaving the screen, or midnight, closes a partial lot.
6. **Next model** ends the work on a part: a known bad cable must be rejected once more, then the partial
   lot is closed, the log book end label is printed, and the next employee code and ALC code can be entered.
   Leaving the screen also closes the lot and prints the end label, without that last check.

The [user manual](eol_tester/assets/manual.md) explains this for operators. The application shows it under
**User manual**.

## Old records

- At start-up, once a day: if anything is older than 120 days, a copy of all records older than 90 days
  goes to both archive folders. Nothing is deleted.
- **Work data > Archive** writes records older than 60, 90 or 120 days to `Desktop/Archive Data` and
  then deletes them from the database. If the file cannot be written, nothing is deleted.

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
| `eol_tester/data/`, `db.py`, `schema.sql` | MySQL |
