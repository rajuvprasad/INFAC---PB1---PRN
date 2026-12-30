# EOL Tester user manual

## Start of the day

1. Start the application. The main menu appears.
2. If a message says that the **system date** is earlier than the last test, the application closes. Correct the date of the computer, with the Line Supervisor and Line Quality Incharge.
3. If a message says that the last test was more than two days ago, consult the Line Supervisor and Line Quality Incharge before testing.

If **Test** is grey, the machine ID or the archive folders are not set. See *Admin*.

## Testing cables

1. Click **Test**.
2. Enter your **employee code**. Only codes approved for this machine are accepted.
3. Scan the **ALC code** of the part. The application connects to the machine and selects the part's program. Check that the part name and picture are right.
4. The message says **Please validate the NG cable**. Test a cable that is known to be bad. This proves that the machine can find a bad cable.
5. If the machine rejects it, a starting label is printed. Paste it in the log book and click **OK**. If the machine accepts it, repeat the validation.
6. When the message says **Ready for the next cable**, put in the next cable and run the machine.
7. The result appears by itself:
- **PASS**: a label is printed. Scan it, as described in the next section.
- **NG**: put the cable aside as NG. No label is printed. The result stays on the screen for two seconds.

## Scanning the label

After a PASS, the box **Printed label scan** opens. Start scanning the printed label within 6 seconds. You do not have to click anything first.

- **OK**: it is the right label.
- **NG**: it is a different label. Do not use it. Paste it in the production log book as NG. The machine gives an alert.
- **\*\*\***: nothing was scanned in time. The machine gives an alert.

A cable with scan result NG or \*\*\* still counts as a good cable in the lot.

## Reading the test screen

![The test screen](manual_test.png)

- **Message bar**, at the top: what to do next. It turns green for PASS and red for NG.
- **Red bar** above the picture: a problem. Read it, then click **Dismiss**.
- **Labels on the picture**: the sensors of the fixture. Blue is on, orange is off.
- **Status boxes** under the picture: green is OK, red is NG, blue is waiting. The camera box is grey when the camera is off, and orange when it reports OK and NG at the same time.
- **Charts**: load and length of the cables tested today. Point at a chart to see the values of one cable.
- **Table at the top right**: the limits of the part, and the values and results of the last cable. *Unreadable* means that a sensor sent no usable value; the cable is then NG.
- **Current lot**: how many good cables are in the lot, and its first and last code.
- **Table at the bottom right**: today's good cables of this part, the newest on top. The colour changes every five cables.

## Lots

When the lot is full, the lot label is printed by itself and a new lot starts. A lot that is not full is closed, and its label printed, when you go to the next model, leave the test screen, or work past midnight.

If a lot label did not print, the lot is still saved. Print it again in **Lot labels**.

## Changing to another part

1. Click **Next model**, next to the part name, and confirm. The button is grey while a cable is being tested or scanned.
2. Test a cable that is known to be bad, as at the start. Repeat this until the machine rejects it.
3. The label of the last lot and the ending label are printed. Paste the ending label in the log book.
4. Enter your employee code and scan the ALC code of the next part.

If you scanned the wrong ALC code and have not started production, **Next model** goes straight back to the employee code.

## Ending work

Click **Main menu**. The label of the last lot and the ending label are printed. Paste the ending label in the log book. Then click **Exit**.

If the ending label does not print, check the printer and click **Retry**.

## Solving problems

- **Not authorized**: the employee code is not in the list for this machine. Ask the supervisor.
- **No part has the ALC code**: scan again. If it stays, the part is not set up in *Model settings*.
- **Has no lot label settings**: set the lot size of the part in *Lot labels*.
- **No port is set** or **cannot open** a port: check the cable, then the port in *Port settings*. Another program may be using the port.
- **PLC: no answer**: check that the machine is on and connected. Testing continues by itself when the PLC answers again.
- **Label not printed**: check that the printer is on, has labels and shows no error. The cable is saved, but it has no label.
- **Lot label not printed**: print it again in *Lot labels*.
- **Cable not saved**: the database could not be reached. The cable has no label and is not counted. Test it again.
- **Is missing or empty**: a file in the folder *station_files* must be filled in. Ask the person who looks after the computer.
- **The EOL Tester is already open**: use the window that is open. Only one can run at a time.

If the problem stays, click **Support** in the main menu for contact details.

## Work data

Shows all test results. Choose the dates, the part and the result, and click **Search**. **Export CSV** saves the list in a file that Excel can open.

**Archive** moves old results from the database to a file in the folder *Archive Data* on the desktop. Choose how many days to keep, click **Archive** and log in. The results are deleted from the database only after the file is written.

The application also copies old results to the two archive folders by itself when it starts. Those results stay in the database.

## Lot labels

**To print a lot label again:** choose the date and the part, click the lot in the list, and click **Print again**. Lots in red have not been printed.

**To set the lot size:** choose the part and the label template, enter the lot size, and click **Save**. Every part needs this before it can be tested.

## Model settings

You need a login. Click a part in the list to change it, or **New part** to add one. Click **Save part** when all three pages are filled in.

- **Part details**: fields with \* are required. The part number and ALC code cannot be changed later. Each part has its own PLC address.
- **Specifications**: one line for each device. L1 to L4 are loads, P1 to P4 are lengths. A cable passes when all its values are within the normal limits, or exactly on them. Fill in the fields and click **Add / replace**. To change a line, click it first.
- **Sensor labels**: click a line, type the text for on and off, and drag the label to its place on the picture. **Reset all** clears all 16 labels.

**Delete part** removes the part from the list. Its test results are kept.

## Port settings

Choose the port and baud rate of each device, and the names of the two label printers. Click **Save**.

To check the connections, click **Connect**. **Read PLC** shows the state of the machine, and **Read L1** to **Read L4** ask a load cell for its value. Length values appear when the sensors send them. Click **Disconnect** when you are done.

## Admin

You need a login.

- **Machine ID**: three characters. The last one is part of every traceability code.
- **Archive folders**: two different folders for the copies of old results, for example on two different disks.
- **Employees**: people who can log in to *Admin*, *Model settings* and the archive. To change a person, click the line. Leave the password empty to keep it.

The employee codes for testing are a separate list, in the file *EmployeeCodes.txt* in the folder *station_files*.
