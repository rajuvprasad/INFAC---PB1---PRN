# EOL Tester user manual

## Start of the day

1. Start the application. The main menu appears in a window. The other pages fill the whole screen: **Main menu** brings you back, and **F11** shows them in a window too. To close the application, click **Exit** or the X of the window.
2. If a message says that the **system date** is earlier than the last test, the application closes. Correct the date of the computer, with the Line Supervisor and Line Quality Incharge.
3. If a message says that the last test was more than two days ago, consult the Line Supervisor and Line Quality Incharge before testing.

If **Test** is grey, the machine ID or the archive folders are not set. See *Admin*.

## Testing cables

1. Click **Test**.
2. Enter your **employee code** in the yellow box at the bottom right. This is your employee number, as registered in *Admin*.
3. Scan the **ALC code** of the part into the blue box beside it. The application connects to the machine and selects the part's program. Check that the part name and picture are right.
4. A starting label is printed. Paste it in the log book and click **OK**.
5. When the message says **Ready for the next cable**, put in the cable and start the machine: press its start button, or click the green **START** at the top right. On a machine with cameras, leave the cable in place while the message asks for it.
6. The result appears by itself after the **2nd pull**:
- **PASS**: a label is printed. Scan it, as described in the next section.
- **NG**: put the cable aside as NG. No label is printed. The result stays on the screen for two seconds.

## Scanning the label

After a PASS, the box **Printed label scan** opens. Start scanning the printed label within 6 seconds. You do not have to click anything first.

- **OK**: it is the right label.
- **NG**: it is a different label. Do not use it. Paste it in the production log book as NG. The machine gives an alert.
- **\*\*\***: nothing was scanned in time. The machine gives an alert.

A cable with scan result NG or \*\*\* still counts as a good cable in the lot.

**To switch the scan off or on:** click the tick beside **Printed label scan** on the test screen, and log in. It works between two cables, and it stays as you set it, also after a restart. While it is off, the labels are still printed, but nothing checks that the right one is on the cable. The result of these cables is **OFF**. The login history shows who switched it.

## Camera checks

The test screen has a frame for each camera with its live picture. Under the picture is its result, and below that what each check found. **ON** means that the camera checks the cables, **OFF** that it does not. A cable passes only when the cameras that are on pass it too.

- **PASS**: everything that was taught for this part is right.
- **NG**: something is wrong: the stripes, the part itself, or the length of the cap or foam.
- **ERROR**: the camera could not judge the cable, or the cap has a different colour. Look for something that covers the cable, a lamp that is off, or a dirty lens. The cable counts as NG.
- **NO CABLE**: the camera found no cable. If the message says that nothing was saved, put the cable in and test it again. Otherwise it was taken out too early, and it is saved as NG.
- **Nothing taught**: this camera does not check this part.

When a cable fails, a window shows for a few seconds what the camera found. You do not have to close it. The picture that was judged stays on the screen until the next cable.

If good cables keep failing, tell the Line Supervisor. The part may have to be taught again, for example after a camera or lamp was moved.

## Reading the test screen

![The test screen](manual_test.png)

- **Message bar**, at the top: what to do next. It turns green for PASS and red for NG.
- **START**, at the top right: starts the machine, like its own start button. **Keep your hands out of the machine before you click it.** It is grey while the machine moves or pulls, and until the last cable is finished.
- **Red bar** above the picture: a problem, and the time it happened. Read it, then click **Dismiss**. If there are more, their number is beside the button, and the next one appears. A problem with the machine disappears by itself when it is over.
- **Labels on the picture**: what the cameras check on this part. Grey is not checked yet, green is PASS, red is NG, and orange is ERROR or NO CABLE. For a part that no camera checks, they are the sensors of the fixture, if it has any: blue is on, orange is off.
- **Status boxes** under the picture: green is OK, red is NG, blue is waiting. The camera box shows the result of camera 1 and 2 together: blue *ON* until the cable is checked, orange for ERROR or NO CABLE. Only for a part that they do not check, it is about the camera that is connected to the PLC: grey when that camera is off, and orange when it reports OK and NG at the same time.
- **LOAD - GRAPH** and **LENGTH - GRAPH**: the values of the cables tested today. A line that keeps moving towards a limit is a reason to call the Line Supervisor before cables fail. Point at a graph to see the values of one cable.
- **UPH - GRAPH**: the good cables of this part in each hour of today. *NOW* is the hour that is not over yet, *DAY* is the whole day.
- **Table at the top right**: the limits of the part, and the values and results of the last cable. Green lines passed, red lines failed. *Unreadable* means that a sensor sent no usable value; the cable is then NG. The reason is in the terminal window the application was started from, which shows a log after every test.
- **CAMERA 1** and **CAMERA 2**: see *Camera checks*.
- **Current lot**: how many good cables are in the lot, and its first and last code.
- **Table at the bottom right**: today's good cables of this part, the newest on top. The colour changes every five cables.

## Lots

When the lot is full, the lot label is printed by itself and a new lot starts. A lot that is not full is closed, and its label printed, when you go to the next model, leave the test screen, or work past midnight.

If a lot label did not print, the lot is still saved. Print it again in **Lot labels**.

## Changing to another part

1. Click the yellow button **CLICK HERE TO MOVE TO NEXT MODEL** at the bottom, and confirm. The button is pale while a cable is being tested or scanned.
2. The message says **Please validate the NG cable**. Test a cable that is known to be bad. This proves that the machine can find a bad cable. Repeat it until the machine rejects the cable.
3. The label of the last lot and the ending label are printed. Paste the ending label in the log book.
4. Enter your employee code and scan the ALC code of the next part.

If you scanned the wrong ALC code and have not tested a cable yet, the same button goes straight back to the employee code. Throw the starting label away then.

## Ending work

Click **Main menu** and confirm with **Yes**. The label of the last lot and the ending label are printed. Paste the ending label in the log book. Then click **Exit**.

If the ending label does not print, check the printer and click **Retry**.

## Solving problems

- **Not authorized**: the employee code is not registered in *Admin*, or the employee was deleted there. Ask the supervisor.
- **No part has the ALC code**: scan again. If it stays, the part is not set up in *Model settings*.
- **Has no lot label settings**: set the lot size of the part in *Lot labels*.
- **No port is set** or **cannot open** a port: check the cable, then the port in *Port settings*. Another program may be using the port.
- **PLC: no answer**: check that the machine is on and connected. Testing continues by itself when the PLC answers again.
- **Connection lost**: check the cable of the sensor. Then click **Main menu** and start again.
- **Testing has stopped**: something unexpected happened. Look in *Work data* whether the last cable was saved. Then click **Main menu** and start again. If it happens again, tell the person who looks after the computer what the message says.
- **Label not printed**: check that the printer is on, has labels and shows no error. The cable is saved, but it has no label.
- **Lot label not printed**: print it again in *Lot labels*.
- **Cable not saved**: the database could not be reached. The cable has no label and is not counted. Test it again.
- **Camera is switched on but no device is chosen**: choose the camera in *Vision settings*, or switch it off there.
- **Camera not responding**: check the USB cable of the camera. It is tried again with every cable.
- **No length values**: the machine finished the 2nd pull, but the length sensor sent nothing. The cable does not pass. Check the cable and the port of the sensor, then test it again.
- **Lengths, but no 2nd pull from the PLC**: the sensor sent values, but the machine did not finish the test. Test the cable again. If it keeps happening, ask the person who looks after the machine to check the 2nd pull addresses in *ProcessStatus.txt*.
- **Camera picture not stored**: the result is saved, only the picture is missing. Ask the person who looks after the computer.
- **The old records were not copied**, on the main menu: check that both archive folders in *Admin* can be reached. Nothing is lost, and the copy is tried again at the next start.
- **Is missing or empty**: a file in the folder *station_files* must be filled in. Ask the person who looks after the computer.
- **The EOL Tester is already open**: use the window that is open. Only one can run at a time.

If the problem stays, click **Support** in the main menu. The page shows whom to call, the details of this machine, and what to have ready before you call.

## Work data

Shows all test results. Choose the dates, the part and the result, and click **Search**. The boxes at the top count the results in the list, and give the share that is OK. Cables that failed are red. **Export CSV** saves the list in a file that Excel can open.

The two frames beside the list are for camera 1 and camera 2. Click a result to see the pictures they took of that cable, and their verdicts. Click a picture to see it large. **No picture** means that none is stored, for example because the camera was off.

**Archive** moves old results from the database to a file in the folder *Archive Data* on the desktop. Choose how many days to keep, click **Archive** and log in. The results are deleted from the database only after the file is written. Their pictures are deleted with them.

The application also copies old results to the two archive folders by itself when it starts. Those results stay in the database.

## Lot labels

You need a login.

**To print a lot label again:** choose the date and the part, click the lot in the list, and click **Print again**. Lots in red have not been printed. If the label was printed before, destroy the old one, so that no serial is used twice.

**To set the lot size:** choose the part and the label template, enter the lot size, and click **Save**. Every part needs this before it can be tested.

## Model settings

You need a login. Click a part in the list to change it, or **New part** to add one. Click **Save part** when *Part details* and *Specifications* are filled in.

- **Part details**: fields with \* are required. The part number and ALC code cannot be changed later. Each part has its own PLC address.
- **Specifications**: one line for each device. L1 to L4 are loads, P1 to P4 are lengths. A cable passes when all its values are within the normal limits, or exactly on them. Fill in the fields and click **Add / replace**. To change a line, click it first.
- **Sensor labels**: only for a fixture with sensors. They can stay empty, and where a camera checks the part, its checks are shown instead. To use one, click a line, type the text for on and off, and drag the label to its place on the picture. **Reset all** clears all 16 labels.

When you save a part that already exists, the application lists what you changed. Check the limits, then click **Yes**. It also asks before you leave a part that is not saved.

**Delete part** removes the part from the list. Its test results are kept.

## Vision settings

You need a login. Choose a camera at the top, then one of its checks: **Stripes**, **Object** or **Optical Measurement**.

- **Configure…**: choose the device, its size and its picture settings. Set these first. After a change of the size or the exposure, teach the parts again.
- **Camera checks the parts**: switches the camera on or off for testing. It is saved at once. While it is off, cables pass without its checks.
- **Teach New Part**: put a good cable in the fixture, click **Capture Frame**, and follow the steps on the right. For the stripes, choose their real colours, even if the picture looks different.
- **Calibrate…**: needed once for each camera before the optical measurement. Click two points whose distance you know, and type the distance.
- **Run Test**: judges the cable in the fixture as in testing. Try a good cable and a bad one after teaching.
- **Re-teach** and **Delete**: click the part in the list first.

Teach a part again when the camera or lamp was moved, or when the part itself has changed.

## Port settings

You need a login.

Choose the port and baud rate of each device, and the names of the two label printers. Click **Save settings**. If this replaces an earlier setting, the application shows the old and the new one and asks first.

To check the connections, click **Connect**. **Read PLC** shows the state of the machine, and **Read L1** to **Read L4** ask a load cell for its value. Length values appear when the sensors send them. Click **Disconnect** when you are done.

## Admin

You need a login.

- **Machine ID**: three characters. The last one is part of every traceability code.
- **Archive folders**: two different folders for the copies of old results, for example on two different disks.
- **Employees**: people who can test cables with their employee number, and log in with their password to *Admin*, *App settings*, *Lot labels*, *Model settings*, *Port settings*, *Vision settings* and the archive. To change a person, click the line. Leave the password empty to keep it. If somebody forgot the password, type a new one here.

The file *EmployeeCodes.txt* in the folder *station_files* can hold more codes, for people who only test cables and must not log in. They cannot print a lot label again either. Whoever must not test any more has to be taken out of both.

## App settings

You need a login.

**Home picture** is the picture beside the buttons of the main menu. Click **Choose picture…** and pick a file. The station keeps its own copy. A wide picture fits best; it is always shown completely. **Use the original** brings the first picture back.

**Login history** lists who logged in and what they did, the newest first: changes of parts, limits, employees, ports, cameras and lot sizes, lot labels that were printed again, the label scan switched on or off, archived results, and the start and end of testing each part. Choose the dates, the employee and what to show, and click **Search**. Logins that were refused are red. Click a line to read all of its details below the list.
