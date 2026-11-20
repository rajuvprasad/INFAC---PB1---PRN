using EOLTester.Common;
using Modbus.Device;
using System;
using System.Collections.Generic;
using System.Configuration;
using System.Data;
using System.Data.OleDb;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.IO.Ports;
using System.Linq;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class TestConsole : Form
    {
        private Stopwatch sw = new Stopwatch();
        private readonly Int32 alcInput_TimeInterval = 200; // 200 for barcode scanner and 3000 for manual entry
        private readonly Int32 printedLabelScanDataInput_TimeInterval = 1500; // 1500 for barcode scanner data
        private readonly Int32 printedLabelScanDataInput_WaitTime = 6000; // 6 secs wait for receiving printed label scan data
        private readonly Int32 alertOn_TimeInterval = 5000; // 5 secs wait until the alert stops
        private readonly Int32 NGResult_Reset_TimeDelay = 2000; // Time Delay on NG result before test revalues reset
        private readonly Int32 Disk_Cache_Settle_TimeDelay = 2000; // Let disk/cache settle a bit (after OK result save and before label print)
        private bool printedLabelScanDataInput_Received = false;
        private string barcodePrintFileName = string.Empty;
        private string barcodePrintFileNamePath = string.Empty;
        private string prnFileContent = string.Empty;
        private string partNumber = string.Empty;
        private string modelName = string.Empty;
        private string vendorCode = string.Empty;
        private string eoNumber = string.Empty;
        private string specialData = string.Empty;
        private string initialID = string.Empty;
        private string supplierSection = string.Empty;
        private DataTable mldDataTable = new DataTable();
        private string lotNo = string.Empty;
        private string traceabilityCode = string.Empty;
        private DateTime today = DateTime.Today;
        private int dataPointX = 0;

        private string machineID = string.Empty;
        private bool startingNGCableValidation = false;
        private bool endingNGCableValidated = false;
        private bool endingNGCableValidation = false;
        private List<string> deviceToRead = new List<string>();

        private string loadcell01Data;
        private string loadcell02Data;
        private string loadcell03Data;
        private string loadcell04Data;

        private double loadcell01Value = 0.0;
        private double loadcell02Value = 0.0;
        private double loadcell03Value = 0.0;
        private double loadcell04Value = 0.0;

        private double L1MaxValue = 0.0;
        private double L2MaxValue = 0.0;
        private double L3MaxValue = 0.0;
        private double L4MaxValue = 0.0;

        private string lvdtData;
        private int noOfValues = 0;
        private double P01Value = 0.0;
        private double P02Value = 0.0;
        private double P03Value = 0.0;
        private double P04Value = 0.0;

        private bool breakLoop = false;
        private bool keepWriting = true;
        private int failCounter = 0;
        private int passCounter = 0;
        private bool blink;

        private bool columnL2 = false;
        private bool columnL3 = false;
        private bool columnL4 = false;
        private bool columnP3 = false;
        private bool columnP4 = false;

        ModbusSerialMaster _modbusMaster;
        private int slaveAddress;
        private string[] inputSensorsArray;
        private string[] processStatusArray;
        private string[] employeeCodesArray;
        private string[] processStatusLabels = { "AUTO", "HOME", "PULL1_OK", "PULL1_NG", "PULL2_OK", "PULL2_NG", "TESTRESULT_OK", "TESTRESULT_NG" };
        private bool rcvdTestRslt = false;
        private List<string> inputSensorsToReadList = new List<string>();
        private string programSelectionPLCAddress = string.Empty;

        private string cam1Result = string.Empty;

        private bool resetPLCOnFormClosing = false;

        private string machineOnPLCCoilAddress = string.Empty;
        private string alertOnPLCCoilAddress = string.Empty;
        private string alertOnNoLabelScan = string.Empty;

        private string lotLabelPrintFileName = string.Empty;
        private int lotSize = 0;
        private LotLabelPrinter _lotPrinter;
        private LotLabelService _lotService;

        // Tracks the async writing loop
        private Task _writerTask;

        // Allows final form close without re-entering shutdown logic
        private bool _allowClose = false;

        // Prevents re-entry during shutdown
        private bool _isClosingInProgress = false;

        // Signals loop to stop immediately
        private volatile bool _isClosing = false;
        
        private string prnFileContent_LogBookStartingEntry = string.Empty;
        private string prnFileContent_LogBookEndingEntry = string.Empty;
        private bool logBookStartingEntryLabelPrinted = false;

        public TestConsole()
        {
            InitializeComponent();
            getAddresses();
            statusStrip1.Padding = new Padding(statusStrip1.Padding.Left, statusStrip1.Padding.Top, statusStrip1.Padding.Left, statusStrip1.Padding.Bottom);
        }

        public void getAddresses()
        {
            string inputSensors = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "InputSensors.txt"));
            if (inputSensors.Length > 0)
                inputSensorsArray = inputSensors.Split(',');
            else
                MessageBox.Show("Input Sensors text file is either missing or empty!!");

            string processStatus = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "ProcessStatus.txt"));
            if (processStatus.Length > 0)
                processStatusArray = processStatus.Split(',');
            else
                MessageBox.Show("Process Status addresses text file is either missing or empty!!");
        }

        private void TestConsole_Load(object sender, EventArgs e)
        {
            if (Common.Utils.getPixels(10M) == 0)
            {
                MessageBox.Show("Monitor/Screen Size is NOT set. Please go to COMPort Settings Form and update Screen Size.");
                this.Close();
                return;
            }

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["MACHINE_ID"] != null)
            {
                lbl_MacID.Text = settings["MACHINE_ID"].Value;
                machineID = settings["MACHINE_ID"].Value;
            }

            machineOnPLCCoilAddress = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "MachineOnPLCCoilAddress.txt"));
            alertOnPLCCoilAddress = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "AlertOnPLCCoilAddress.txt"));
            alertOnNoLabelScan = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "AlertOnNoLabelScan.txt"));

            // Base folder where your .prn files are stored
            string prnBasePath = AppDomain.CurrentDomain.BaseDirectory;

            // Shared printer engine
            _lotPrinter = new LotLabelPrinter(Common.Constants.lotPrinterName, prnBasePath);

            // Lot service that uses DB + printer
            _lotService = new LotLabelService(Common.Constants.dbConnectionString, _lotPrinter);

            this.ActiveControl = txt_EmpCode;
            txt_EmpCode.ReadOnly = false;
            openCOMPorts();
        }

        private void openCOMPorts()
        {
            bool comPortSettings = true;

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["COMPORT_LVDT"] != null && settings["BAUDRATE_LVDT"] != null && settings["COMPORT_LVDT"].Value != string.Empty && settings["BAUDRATE_LVDT"].Value != string.Empty)
            {
                if (serialPort_LVDT.IsOpen) serialPort_LVDT.Close();
                OpenPort(serialPort_LVDT, settings["COMPORT_LVDT"].Value, settings["BAUDRATE_LVDT"].Value);
            }
            else
                comPortSettings = false;

            if (settings["COMPORT_PLC"] != null && settings["BAUDRATE_PLC"] != null && settings["STATION_ID_PLC"] != null && settings["COMPORT_PLC"].Value != string.Empty && settings["BAUDRATE_PLC"].Value != string.Empty && settings["STATION_ID_PLC"].Value != string.Empty)
            {
                Int32.TryParse(settings["STATION_ID_PLC"].Value, out slaveAddress);
                if (serialPort_PLC.IsOpen)
                {
                    _modbusMaster.Dispose();
                    _modbusMaster = null;

                    ClosePort(serialPort_PLC);
                }
                OpenPort(serialPort_PLC, settings["COMPORT_PLC"].Value, settings["BAUDRATE_PLC"].Value);

                _modbusMaster = ModbusSerialMaster.CreateRtu(serialPort_PLC);
                _modbusMaster.Transport.ReadTimeout = 500;
                _modbusMaster.Transport.WriteTimeout = 500;
                _modbusMaster.Transport.Retries = 0;
            }
            else
                comPortSettings = false;

            if (settings["COMPORT_LOADCELL_01"] != null && settings["BAUDRATE_LOADCELL_01"] != null && settings["COMPORT_LOADCELL_01"].Value != string.Empty && settings["BAUDRATE_LOADCELL_01"].Value != string.Empty)
            {
                if (serialPort_L1.IsOpen) serialPort_L1.Close();
                OpenPort(serialPort_L1, settings["COMPORT_LOADCELL_01"].Value, settings["BAUDRATE_LOADCELL_01"].Value);
            }
            else
                comPortSettings = false;

            if (settings["COMPORT_LOADCELL_02"] != null && settings["BAUDRATE_LOADCELL_02"] != null && settings["COMPORT_LOADCELL_02"].Value != string.Empty && settings["BAUDRATE_LOADCELL_02"].Value != string.Empty)
            {
                if (serialPort_L2.IsOpen) serialPort_L2.Close();
                OpenPort(serialPort_L2, settings["COMPORT_LOADCELL_02"].Value, settings["BAUDRATE_LOADCELL_02"].Value);
            }

            if (settings["COMPORT_LOADCELL_03"] != null && settings["BAUDRATE_LOADCELL_03"] != null && settings["COMPORT_LOADCELL_03"].Value != string.Empty && settings["BAUDRATE_LOADCELL_03"].Value != string.Empty)
            {
                if (serialPort_L3.IsOpen) serialPort_L3.Close();
                OpenPort(serialPort_L3, settings["COMPORT_LOADCELL_03"].Value, settings["BAUDRATE_LOADCELL_03"].Value);
            }

            if (settings["COMPORT_LOADCELL_04"] != null && settings["BAUDRATE_LOADCELL_04"] != null && settings["COMPORT_LOADCELL_04"].Value != string.Empty && settings["BAUDRATE_LOADCELL_04"].Value != string.Empty)
            {
                if (serialPort_L4.IsOpen) serialPort_L4.Close();
                OpenPort(serialPort_L4, settings["COMPORT_LOADCELL_04"].Value, settings["BAUDRATE_LOADCELL_04"].Value);
            }

            if (!comPortSettings)
            {
                MessageBox.Show("Please check COM Port Settings page...");
            }
        }

        private void OpenPort(SerialPort serialPort, string port, string baudrate)
        {
            // Open Port...
            serialPort.PortName = port;
            serialPort.BaudRate = int.Parse(baudrate);
            serialPort.Parity = Parity.None;
            serialPort.StopBits = StopBits.One;
            serialPort.DataBits = 8;
            serialPort.Open();
            serialPort.ReadTimeout = SerialPort.InfiniteTimeout;
            serialPort.WriteTimeout = 1000;
        }

        private void resizePictureBoxImage(PictureBox pictureBox)
        {
            var imageSize = pictureBox.Image.Size;
            var fitSize = pictureBox.ClientSize;
            pictureBox.SizeMode = imageSize.Width > fitSize.Width || imageSize.Height > fitSize.Height ? PictureBoxSizeMode.Zoom : PictureBoxSizeMode.CenterImage;
        }

        private void txt_EmpCode_KeyPress(object sender, KeyPressEventArgs e)
        {
            if (e.KeyChar == Convert.ToChar(Keys.Enter))
            {
                string employeeCodes = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "EmployeeCodes.txt"));
                if (employeeCodes.Length > 0)
                {
                    employeeCodesArray = employeeCodes.Split(',');

                    if (employeeCodesArray.Contains<string>(txt_EmpCode.Text))
                    {
                        txt_EmpCode.ReadOnly = true;
                        txt_ALC.ReadOnly = false;
                        this.ActiveControl = txt_ALC;
                    }
                    else
                    {
                        MessageBox.Show("Employee code: " + txt_EmpCode.Text + " is NOT AUTHORIZED to operate this machine, please consult SUPERVISOR.");
                        txt_EmpCode.Text = string.Empty;
                        this.ActiveControl = txt_EmpCode;
                    }
                }
                else
                {
                    MessageBox.Show("Employee Codes text file is either missing or empty!!");
                }
                e.Handled = true; 
            }
        }

        private async void txt_ALC_TextChanged(object sender, EventArgs e)
        {
            if (txt_ALC.Text.Length == 1)
            {
                sw.Start();
                do
                {
                    await Task.Delay(10);
                } while (sw.ElapsedMilliseconds < alcInput_TimeInterval);
                txt_ALC.ReadOnly = true;
                sw.Reset();

                bool partExists = false;
                barcodePrintFileName = string.Empty;
                prnFileContent = string.Empty;

                //using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = "SELECT * FROM TBL_MODEL_MASTER WHERE MM_ALC_CODE = @alcCode AND MM_STATUS = @isActive";
                    cmd.Parameters.AddWithValue("alcCode", txt_ALC.Text);
                    cmd.Parameters.AddWithValue("isActive", true);
                    dbCon.Open();
                    var reader = cmd.ExecuteReader();
                    while (reader.Read())
                    {
                        partNumber = reader["MM_PART_NUMBER"].ToString().ToUpper();
                        modelName = reader["MM_MODEL_NAME"].ToString().ToUpper();
                        vendorCode = reader["MM_VENDOR_CODE"].ToString().ToUpper();
                        eoNumber = reader["MM_EO_NUMBER"].ToString().ToUpper();
                        specialData = reader["MM_SPECIAL_DATA"].ToString().ToUpper();
                        initialID = reader["MM_INITIAL_ID"].ToString().ToUpper();
                        supplierSection = reader["MM_SUPPLIER_SECTION"].ToString().ToUpper();
                        lbl_PartNameAndNumber.Text = modelName + " - " + partNumber;
                        string imagePath = reader["MM_IMAGE_PATH"].ToString();
                        if (imagePath.Length > 0)
                        {
                            pictureBox_PartImage.Image = Image.FromFile(imagePath);
                            resizePictureBoxImage(pictureBox_PartImage);
                        }
                        barcodePrintFileName = reader["MM_BARCODE_PRN_FILE_NAME"].ToString();
                        if (!string.IsNullOrWhiteSpace(barcodePrintFileName) && !(barcodePrintFileName == "NO_BARCODE_PRINT_FILE"))
                        {
                            barcodePrintFileNamePath = AppDomain.CurrentDomain.BaseDirectory + barcodePrintFileName;
                            Path.GetInvalidPathChars().ToList().ForEach(c => barcodePrintFileNamePath = barcodePrintFileNamePath.Replace(c.ToString(), ""));
                            prnFileContent = File.ReadAllText(barcodePrintFileNamePath);
                        }

                        programSelectionPLCAddress = reader["MM_PLC_ADDRESS"].ToString().Substring(1);
                        ushort writePLCCoilAddress = (ushort)Convert.ToUInt32(programSelectionPLCAddress, 16);
                        _modbusMaster.WriteSingleCoil((byte)slaveAddress, writePLCCoilAddress, true);

                        // Writing to PLC for Machine On function
                        if (machineOnPLCCoilAddress.Length > 0)
                        {
                            ushort writeMachineOnPLCCoilAddress = (ushort)Convert.ToUInt32(machineOnPLCCoilAddress.Substring(1), 16);
                            _modbusMaster.WriteSingleCoil((byte)slaveAddress, writeMachineOnPLCCoilAddress, true);
                        }
                        else
                        {
                            MessageBox.Show("Machine On PLC Coil Address text file is either missing or empty!!");
                        }

                        var path1 = AppDomain.CurrentDomain.BaseDirectory + Constants.logBookStartingEntryPrintFileName;
                        Path.GetInvalidPathChars().ToList().ForEach(c => path1 = path1.Replace(c.ToString(), ""));
                        prnFileContent_LogBookStartingEntry = File.ReadAllText(path1);

                        var path2 = AppDomain.CurrentDomain.BaseDirectory + Constants.logBookEndingEntryPrintFileName;
                        Path.GetInvalidPathChars().ToList().ForEach(c => path2 = path2.Replace(c.ToString(), ""));
                        prnFileContent_LogBookEndingEntry = File.ReadAllText(path2);

                        partExists = true;
                    }
                }

                if (partExists)
                {
                    // Gets Lot Label Settings
                    bool settingsFound = false;
                    try
                    {
                        using (var conn = new OleDbConnection(Common.Constants.dbConnectionString))
                        using (var cmd = conn.CreateCommand())
                        {
                            cmd.CommandText = @"SELECT PRN_FILE_NAME, LOT_SIZE FROM TBL_LOT_LABEL_SETTINGS WHERE PART_NUMBER = ?";
                            cmd.Parameters.AddWithValue("?", partNumber);

                            conn.Open();
                            using (var rdr = cmd.ExecuteReader())
                            {
                                if (rdr.Read())
                                {
                                    settingsFound = true;

                                    if (rdr["PRN_FILE_NAME"] != DBNull.Value)
                                        lotLabelPrintFileName = rdr["PRN_FILE_NAME"].ToString().Trim();

                                    if (rdr["LOT_SIZE"] != DBNull.Value)
                                        int.TryParse(rdr["LOT_SIZE"].ToString(), out lotSize);
                                }
                            }
                        }
                    }
                    catch (Exception ex)
                    {
                        MessageBox.Show("Error reading Lot Label settings: " + ex.Message, "Database Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                        return;
                    }

                    if (!settingsFound)
                    {
                        MessageBox.Show("Lot Label Settings missing for Part Number: " + partNumber + ". Please go to LotLabelConsole Form and configure first.", "Missing Lot Settings", MessageBoxButtons.OK, MessageBoxIcon.Warning);
                        return;
                    }

                    // Performs the crash/restart recovery logic and sets internal state for Lot Labels.
                    _lotService.InitForPartDay(partNumber, DateTime.Today, lotSize, txt_EmpCode.Text, lotLabelPrintFileName, modelName);
                    UpdateCurrentLotProgressUi();

                    //using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                    using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
                    {
                        dbCon.Open();
                        OleDbDataAdapter adapter = new OleDbDataAdapter(" SELECT MS_DESCRIPTION, MS_DEVICE, MS_NORMAL_MIN, MS_UNIT, MS_NORMAL_MAX FROM TBL_MODEL_SPECIFICATION WHERE MS_PART_NUMBER = '" + partNumber + "' ORDER BY MS_DEVICE ", dbCon);
                        DataTable dataTable = new DataTable();
                        adapter.Fill(dataTable);

                        dGV_Spec.AutoGenerateColumns = false;
                        dGV_Spec.DataSource = dataTable;
                        dGV_Spec.ClearSelection();
                    }

                    foreach (DataGridViewRow row in dGV_Spec.Rows)
                    {
                        if (dGV_Spec.Rows.Count <= 4)
                            row.Height = 72;
                        else
                            row.Height = 36;

                        string val = row.Cells["MS_DEVICE"].Value.ToString().ToUpper();
                        deviceToRead.Add(val);
                        if (val.Equals("L2"))
                        {
                            dGV_Data.Columns["L02"].Visible = true;
                            columnL2 = true;
                        }
                        else if (val.Equals("L3"))
                        {
                            dGV_Data.Columns["L03"].Visible = true;
                            columnL3 = true;
                        }
                        else if (val.Equals("L4"))
                        {
                            dGV_Data.Columns["L04"].Visible = true;
                            columnL4 = true;
                        }
                        else if (val.Equals("P3"))
                        {
                            dGV_Data.Columns["P3"].Visible = true;
                            columnP3 = true;
                        }
                        else if (val.Equals("P4"))
                        {
                            dGV_Data.Columns["P4"].Visible = true;
                            columnP4 = true;
                        }
                    }

                    //using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                    using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
                    {
                        dbCon.Open();
                        OleDbDataAdapter adapter = new OleDbDataAdapter(" SELECT MLD_LABEL_ID, MLD_ON_STATUS, MLD_OFF_STATUS, MLD_X, MLD_Y, MLD_FONT FROM TBL_MODEL_LABEL_DETAILS WHERE MLD_PART_NUMBER = '" + partNumber + "' ", dbCon);
                        adapter.Fill(mldDataTable);

                        foreach (DataRow row in mldDataTable.Rows)
                        {
                            if (row.Field<string>("MLD_ON_STATUS").Trim() != string.Empty)
                            {
                                inputSensorsToReadList.Add(row.Field<string>("MLD_LABEL_ID"));
                                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Visible = true;
                                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Text = row.Field<string>("MLD_OFF_STATUS");
                                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().ForeColor = Color.OrangeRed;
                                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Font = new FontConverter().ConvertFromString(row.Field<String>("MLD_FONT")) as Font;
                                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Location = new Point(row.Field<int>("MLD_X"), row.Field<int>("MLD_Y"));
                            }
                        }
                    }

                    display_Data();
                    load_Graph();
                    getLotNumber();

                    messageLabel.Text = "Please Validate NG Cable...";
                    messageLabel.ForeColor = Color.Black;
                    startingNGCableValidation = true;

                    // Start the async writing loop and keep reference
                    _writerTask = start_CheckAsync();
                }
                else
                {
                    MessageBox.Show("Scanned Part Does NOT Exist...");
                    txt_ALC.Text = string.Empty;
                    txt_ALC.ReadOnly = false;
                    txt_ALC.Focus();
                }
            }
        }

        private async void ReadSensorInputs()
        {
            ushort sensorAddress;
            int index;
            bool result;

            do
            {
                foreach (string inputSensor in inputSensorsToReadList)
                {
                    index = Convert.ToInt16(inputSensor.Substring(1));
                    sensorAddress = (ushort)Convert.ToUInt32(inputSensorsArray[index].Substring(1), 16);
                    result = (_modbusMaster.ReadInputs((byte)slaveAddress, sensorAddress, 1))[0];

                    if (result)
                    {
                        this.Controls.Find(inputSensor, true).FirstOrDefault().Text = mldDataTable.Rows[index].Field<string>("MLD_ON_STATUS");
                        this.Controls.Find(inputSensor, true).FirstOrDefault().ForeColor = Color.Blue;
                    }
                    else
                    {
                        this.Controls.Find(inputSensor, true).FirstOrDefault().Text = mldDataTable.Rows[index].Field<string>("MLD_OFF_STATUS");
                        this.Controls.Find(inputSensor, true).FirstOrDefault().ForeColor = Color.OrangeRed;
                    }
                }
                await Task.Delay(200);
            } while (!rcvdTestRslt);
        }

        private async void ReadCoils()
        {
            rcvdTestRslt = false;

            ushort autoAddress = (ushort)Convert.ToUInt32(processStatusArray[0].Substring(1), 16);
            ushort homeAddress = (ushort)Convert.ToUInt32(processStatusArray[1].Substring(1), 16);
            ushort pull1OKAddress = (ushort)Convert.ToUInt32(processStatusArray[2].Substring(1), 16);
            ushort pull1NGAddress = (ushort)Convert.ToUInt32(processStatusArray[3].Substring(1), 16);
            ushort pull2OKAddress = (ushort)Convert.ToUInt32(processStatusArray[4].Substring(1), 16);
            ushort pull2NGAddress = (ushort)Convert.ToUInt32(processStatusArray[5].Substring(1), 16);
            ushort testResultOKAddress = (ushort)Convert.ToUInt32(processStatusArray[6].Substring(1), 16);
            ushort testResultNGAddress = (ushort)Convert.ToUInt32(processStatusArray[7].Substring(1), 16);
            ushort cam1OKAddress = (ushort)Convert.ToUInt32(processStatusArray[8].Substring(1), 16);
            ushort cam1NGAddress = (ushort)Convert.ToUInt32(processStatusArray[9].Substring(1), 16);
            ushort cam1ONOFFAddress = (ushort)Convert.ToUInt32(processStatusArray[10].Substring(1), 16);

            do
            {
                bool autoResult = (_modbusMaster.ReadCoils((byte)slaveAddress, autoAddress, 1))[0];
                bool homeResult = (_modbusMaster.ReadCoils((byte)slaveAddress, homeAddress, 1))[0];
                bool pull1OKResult = (_modbusMaster.ReadCoils((byte)slaveAddress, pull1OKAddress, 1))[0];
                bool pull1NGResult = (_modbusMaster.ReadCoils((byte)slaveAddress, pull1NGAddress, 1))[0];
                bool pull2OKResult = (_modbusMaster.ReadCoils((byte)slaveAddress, pull2OKAddress, 1))[0];
                bool pull2NGResult = (_modbusMaster.ReadCoils((byte)slaveAddress, pull2NGAddress, 1))[0];
                bool testResultOKResult = (_modbusMaster.ReadCoils((byte)slaveAddress, testResultOKAddress, 1))[0];
                bool testResultNGResult = (_modbusMaster.ReadCoils((byte)slaveAddress, testResultNGAddress, 1))[0];
                bool cam1OKResult = (_modbusMaster.ReadCoils((byte)slaveAddress, cam1OKAddress, 1))[0];
                bool cam1NGResult = (_modbusMaster.ReadCoils((byte)slaveAddress, cam1NGAddress, 1))[0];
                bool cam1ONOFFResult = (_modbusMaster.ReadCoils((byte)slaveAddress, cam1ONOFFAddress, 1))[0];

                if (autoResult)
                    Controls.Find(processStatusLabels[0], true).FirstOrDefault().BackColor = Color.Lime;
                else
                    Controls.Find(processStatusLabels[0], true).FirstOrDefault().BackColor = Color.DeepSkyBlue;

                if (homeResult)
                    Controls.Find(processStatusLabels[1], true).FirstOrDefault().BackColor = Color.Lime;
                else
                    Controls.Find(processStatusLabels[1], true).FirstOrDefault().BackColor = Color.DeepSkyBlue;

                if (pull1OKResult)
                    Controls.Find(processStatusLabels[2].Substring(0, processStatusLabels[2].IndexOf('_')), true).FirstOrDefault().BackColor = Color.Lime;
                else if (pull1NGResult)
                    Controls.Find(processStatusLabels[2].Substring(0, processStatusLabels[2].IndexOf('_')), true).FirstOrDefault().BackColor = Color.OrangeRed;
                else if (!pull1OKResult && !pull1NGResult)
                    Controls.Find(processStatusLabels[2].Substring(0, processStatusLabels[2].IndexOf('_')), true).FirstOrDefault().BackColor = Color.DeepSkyBlue;

                if (pull2OKResult)
                    Controls.Find(processStatusLabels[4].Substring(0, processStatusLabels[4].IndexOf('_')), true).FirstOrDefault().BackColor = Color.Lime;
                else if (pull2NGResult)
                    Controls.Find(processStatusLabels[4].Substring(0, processStatusLabels[4].IndexOf('_')), true).FirstOrDefault().BackColor = Color.OrangeRed;
                else if (!pull2OKResult && !pull2NGResult)
                    Controls.Find(processStatusLabels[4].Substring(0, processStatusLabels[4].IndexOf('_')), true).FirstOrDefault().BackColor = Color.DeepSkyBlue;

                if (testResultOKResult)
                    Controls.Find(processStatusLabels[6].Substring(0, processStatusLabels[6].IndexOf('_')), true).FirstOrDefault().BackColor = Color.Lime;
                else if (testResultNGResult)
                    Controls.Find(processStatusLabels[6].Substring(0, processStatusLabels[6].IndexOf('_')), true).FirstOrDefault().BackColor = Color.OrangeRed;
                else if (!testResultOKResult && !testResultNGResult)
                    Controls.Find(processStatusLabels[6].Substring(0, processStatusLabels[6].IndexOf('_')), true).FirstOrDefault().BackColor = Color.DeepSkyBlue;

                if (cam1ONOFFResult)
                {
                    if (cam1OKResult && cam1NGResult)
                    {
                        CAM1STATUS.Text = "CAMERA ONE ERROR";
                        CAM1STATUS.BackColor = Color.Orange;
                    }
                    else if (!cam1OKResult && !cam1NGResult)
                    {
                        CAM1STATUS.Text = "CAMERA ONE ON";
                        CAM1STATUS.BackColor = Color.DeepSkyBlue;
                    }
                    else
                    {
                        if (cam1OKResult)
                        {
                            CAM1STATUS.BackColor = Color.Lime;
                            CAM1STATUS.Text = "CAMERA ONE PASS";
                            cam1Result = "PASS";
                        }
                        else if (cam1NGResult)
                        {
                            CAM1STATUS.BackColor = Color.Red;
                            CAM1STATUS.Text = "CAMERA ONE NG";
                        }
                    }
                }
                else
                {
                    CAM1STATUS.Text = "CAMERA ONE OFF";
                    cam1Result = "OFF";
                }

                if (testResultOKResult) rcvdTestRslt = true;
                else if (testResultNGResult) rcvdTestRslt = true;

                await Task.Delay(200);

            } while (!rcvdTestRslt);
        }

        private async Task start_CheckAsync()
        {
            ReadCoils();
            ReadSensorInputs();

            // Wait until we have values or break is requested
            do
            {
                // Exit immediately if shutdown started
                if (_isClosing || breakLoop)
                    break;
                
                await Task.Delay(50);

                if (keepWriting)
                {
                    // Safe writes (prevent crash during shutdown timing)
                    try { if (serialPort_L1?.IsOpen == true) serialPort_L1.Write("ID01P"); } catch { }

                    if (columnL2)
                        try { if (serialPort_L2?.IsOpen == true) serialPort_L2.Write("ID01P"); } catch { }

                    if (columnL3)
                        try { if (serialPort_L3?.IsOpen == true) serialPort_L3.Write("ID01P"); } catch { }

                    if (columnL4)
                        try { if (serialPort_L4?.IsOpen == true) serialPort_L4.Write("ID01P"); } catch { }
                }
            }
            while (noOfValues == 0);

            if (!breakLoop)
            {
                // Evaluate each spec row
                foreach (DataGridViewRow row in dGV_Spec.Rows)
                {
                    string dev = row.Cells["MS_DEVICE"].Value.ToString();
                    double actual =
                        dev == "L1" ? L1MaxValue :
                        dev == "L2" ? L2MaxValue :
                        dev == "L3" ? L3MaxValue :
                        dev == "L4" ? L4MaxValue :
                        dev == "P1" ? P01Value :
                        dev == "P2" ? P02Value :
                        dev == "P3" ? P03Value :
                        dev == "P4" ? P04Value : 0.0;

                    row.Cells["ACTUAL"].Value = actual;

                    double min = double.Parse(row.Cells["MS_NORMAL_MIN"].Value.ToString());
                    double max = double.Parse(row.Cells["MS_NORMAL_MAX"].Value.ToString());

                    if (actual < min || actual > max)
                    {
                        row.Cells["RESULT"].Value = "NG";
                        row.Cells["RESULT"].Style.ForeColor = Color.OrangeRed;
                        failCounter++;
                    }
                    else
                    {
                        row.Cells["RESULT"].Value = "PASS";
                        row.Cells["RESULT"].Style.ForeColor = Color.Blue;
                        passCounter++;
                    }
                }

                // new variable introduced for enforcing delay in case of NG before resetting the test values on the form
                var isNG = false;

                // Freeze time for consistency
                var now = DateTime.Now;

                // NG cable validations
                if (startingNGCableValidation)
                {
                    isNG = true;
                    if (failCounter > 0)
                    {
                        messageLabel.Text = "NG Validation successful, continue to testing...";
                        startingNGCableValidation = false;

                        var prnContent = BuildLogBookPrnTextFromCurrentValues(prnFileContent_LogBookStartingEntry, now);
                        await Task.Delay(Disk_Cache_Settle_TimeDelay);
                        await PrintLogBookLabelAsync(prnContent);
                        logBookStartingEntryLabelPrinted = true;

                        MessageBox.Show(
                            "Take the Printed Label and paste it in the Log Book as Starting Label.",
                            "Part Starting Label",
                            MessageBoxButtons.OK,
                            MessageBoxIcon.Information
                        );
                    }
                    else
                    {
                        messageLabel.Text = "NG Validation NOT OK, please repeat NG Validation...";
                    }
                }
                else if (endingNGCableValidation)
                {
                    isNG = true;
                    if (failCounter > 0)
                    {
                        messageLabel.Text = "NG Validation successful.";
                        endingNGCableValidated = true;
                        endingNGCableValidation = false;

                        ushort writePLCCoilAddress = (ushort)Convert.ToUInt32(programSelectionPLCAddress, 16);
                        _modbusMaster.WriteSingleCoil((byte)slaveAddress, writePLCCoilAddress, false);
                    }
                    else
                    {
                        messageLabel.Text = "NG Validation NOT OK, please repeat NG Validation...";
                        endingNGCableValidated = false;
                    }
                }
                else
                {
                    // ----- MAIN PASS/NG DECISION -----
                    if (passCounter == dGV_Spec.Rows.Count)
                    {
                        var todayDateOnly = now.Date;

                        // New day? reset lot counter
                        if ((todayDateOnly - today).TotalDays >= 1)
                        {
                            lotNo = "0";
                            today = todayDateOnly;
                        }

                        // Safe parse & increment lot number
                        if (!int.TryParse(lotNo, out var j)) j = 0;
                        j += 1;

                        // machineID is fixed 3 chars → use last char
                        string machineTail = machineID.Substring(2);
                        string traceabilityCodeTemp = $"{now:yyMMdd}I{machineTail}G1A{j:D7}";

                        // Pre-check duplicate for today
                        if (ExistsTraceCode(partNumber, todayDateOnly, traceabilityCodeTemp))
                        {
                            MessageBox.Show(
                                $"Generated Traceability Code: {traceabilityCodeTemp} for Part Number: {partNumber} already exists among today's records in the Database. The current test result will be saved as 'NG'.",
                                "Duplicate Traceability Code", MessageBoxButtons.OK, MessageBoxIcon.Warning);

                            save_Testing_Data("NG", now);
                            isNG = true;
                        }
                        else
                        {
                            // Assign only on success path
                            lotNo = j.ToString("D7");
                            traceabilityCode = traceabilityCodeTemp;

                            // (1) SAVE (this version also enqueues a PRINT_JOBS row in the same transaction)
                            save_Testing_Data("OK", now);

                            // (2) Build PRN text from current values (you already have this)
                            var prnText = BuildPrnTextFromCurrentValues(now);

                            // (3) Let disk/cache settle a bit (tune 300–1000 ms for your hardware)
                            await Task.Delay(Disk_Cache_Settle_TimeDelay);

                            // (4) Optional but wise: make printing conditional on a fresh read
                            if (VerifyRowExists(partNumber, traceabilityCode, now))
                            {
                                await PrintBarcodeLabelAsync(prnText);
                            }

                            // (5) Check for Full Lot ready and Print Lot Label and Save Data to DB
                            _lotService.OnCableOk(traceabilityCode);
                            UpdateCurrentLotProgressUi();
                        }
                    }
                    else
                    {
                        save_Testing_Data("NG", now);
                        isNG = true;
                    }

                    // ----- Chart maintenance -----
                    if (loadChart.Series["L1"].Points.Count >= 1000)
                    {
                        loadChart.Series["L1"].Points.RemoveAt(0);
                        if (columnL2) loadChart.Series["L2"].Points.RemoveAt(0);
                        if (columnL3) loadChart.Series["L3"].Points.RemoveAt(0);
                        if (columnL4) loadChart.Series["L4"].Points.RemoveAt(0);

                        lengthChart.Series["P1"].Points.RemoveAt(0);
                        lengthChart.Series["P2"].Points.RemoveAt(0);
                        if (columnP3) lengthChart.Series["P3"].Points.RemoveAt(0);
                        if (columnP4) lengthChart.Series["P4"].Points.RemoveAt(0);
                    }

                    loadChart.Series["L1"].Points.AddXY(dataPointX, L1MaxValue);
                    if (columnL2) loadChart.Series["L2"].Points.AddXY(dataPointX, L2MaxValue);
                    if (columnL3) loadChart.Series["L3"].Points.AddXY(dataPointX, L3MaxValue);
                    if (columnL4) loadChart.Series["L4"].Points.AddXY(dataPointX, L4MaxValue);

                    lengthChart.Series["P1"].Points.AddXY(dataPointX, P01Value);
                    lengthChart.Series["P2"].Points.AddXY(dataPointX, P02Value);
                    if (columnP3) lengthChart.Series["P3"].Points.AddXY(dataPointX, P03Value);
                    if (columnP4) lengthChart.Series["P4"].Points.AddXY(dataPointX, P04Value);

                    lengthChart.ResetAutoValues();
                    loadChart.ResetAutoValues();

                    dataPointX++;
                }

                if (isNG) await Task.Delay(NGResult_Reset_TimeDelay);
                resetTestParameters();
                resetDGVSpecData();

                // PLC: Machine On
                if (machineOnPLCCoilAddress.Length > 0)
                {
                    ushort writeMachineOnPLCCoilAddress = (ushort)Convert.ToUInt32(machineOnPLCCoilAddress.Substring(1), 16);
                    _modbusMaster.WriteSingleCoil((byte)slaveAddress, writeMachineOnPLCCoilAddress, true);
                }
                else
                {
                    MessageBox.Show("Machine On PLC Coil Address text file is either missing or empty!!");
                }

                // Start the async writing loop and keep reference
                _writerTask = start_CheckAsync();

                /*                
                    if (!endingNGCableValidated)
                        start_CheckAsync();   // consider looping instead of recursion
                    else
                        refreshFormForNextPart();
                */
            }
            else
            {
                breakLoop = false;
            }

            // -------- Local helper methods --------
            bool ExistsTraceCode(string part, DateTime recordDate, string traceCode)
            {
                using (var con = new OleDbConnection(Common.Constants.dbConnectionString))
                using (var cmd = con.CreateCommand())
                {
                    cmd.CommandText =
                        "SELECT COUNT(*) FROM TBL_TEST_DATA " +
                        "WHERE TD_PART_NUMBER = ? AND TD_RECORD_DATE = ? AND TD_TRACEABILITY_CODE = ?";
                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = part?.Trim();
                    cmd.Parameters.Add("?", OleDbType.Date).Value = recordDate.Date;
                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceCode?.Trim();

                    con.Open();
                    return Convert.ToInt32(cmd.ExecuteScalar()) > 0;
                }
            }

            bool VerifyRowExists(string part, string traceCode, DateTime recordDate)
            {
                using (var con = new OleDbConnection(Common.Constants.dbConnectionString))
                using (var cmd = con.CreateCommand())
                {
                    cmd.CommandText =
                        "SELECT COUNT(*) FROM TBL_TEST_DATA " +
                        "WHERE TD_PART_NUMBER = ? AND TD_TRACEABILITY_CODE = ?";
                    //"WHERE TD_PART_NUMBER = ? AND TD_RECORD_DATE = ? AND TD_TRACEABILITY_CODE = ?";
                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = part?.Trim();
                    //cmd.Parameters.Add("?", OleDbType.Date).Value = recordDate.Date;
                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceCode?.Trim();

                    con.Open();
                    return Convert.ToInt32(cmd.ExecuteScalar()) > 0;
                }
            }
        }

        private void save_Testing_Data(string status, DateTime now)
        {
            var recordDate = now.Date;                          // date-only (00:00:00)
            var dateTimeNoMs = GetDateWithoutMilliseconds(now);   // strips milliseconds
            bool isOk = status.Equals("OK", StringComparison.OrdinalIgnoreCase);

            using (var dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            {
                dbCon.Open();
                using (var tx = dbCon.BeginTransaction())
                {
                    try
                    {
                        // -------------------- (1) INSERT TBL_TEST_DATA --------------------
                        using (var cmd = dbCon.CreateCommand())
                        {
                            cmd.Transaction = tx;

                            // Build dynamic SQL exactly like you already do:
                            cmd.CommandText = "INSERT INTO TBL_TEST_DATA (TD_MACHINE_ID, TD_PART_NUMBER";
                            if (isOk) cmd.CommandText += ", TD_LOT_NUMBER, TD_TRACEABILITY_CODE";
                            cmd.CommandText += ", TD_RECORD_DATE, TD_DATETIME, L1";
                            if (columnL2) cmd.CommandText += ", L2";
                            if (columnL3) cmd.CommandText += ", L3";
                            if (columnL4) cmd.CommandText += ", L4";
                            cmd.CommandText += ", P1, P2";
                            if (columnP3) cmd.CommandText += ", P3";
                            if (columnP4) cmd.CommandText += ", P4";
                            cmd.CommandText += ", CAM1, TD_OVERALL_STATUS, TD_EMPLOYEE_CODE) VALUES (";

                            // Add positional placeholders in exact order:
                            var placeholders = new List<string>();
                            placeholders.Add("?"); // macId
                            placeholders.Add("?"); // partNumber
                            if (isOk) { placeholders.Add("?"); placeholders.Add("?"); } // lotNo, traceabilityCode
                            placeholders.Add("?"); // recordDate
                            placeholders.Add("?"); // dateTimeNoMs
                            placeholders.Add("?"); // L1
                            if (columnL2) placeholders.Add("?");
                            if (columnL3) placeholders.Add("?");
                            if (columnL4) placeholders.Add("?");
                            placeholders.Add("?"); // P1
                            placeholders.Add("?"); // P2
                            if (columnP3) placeholders.Add("?");
                            if (columnP4) placeholders.Add("?");
                            placeholders.Add("?"); // CAM1
                            placeholders.Add("?"); // status
                            placeholders.Add("?"); // empCode

                            cmd.CommandText += string.Join(",", placeholders) + ")";

                            // Params in exact order
                            cmd.Parameters.Add("?", OleDbType.VarWChar).Value = machineID;
                            cmd.Parameters.Add("?", OleDbType.VarWChar).Value = partNumber;
                            if (isOk)
                            {
                                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = lotNo;
                                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceabilityCode;
                            }
                            cmd.Parameters.Add("?", OleDbType.Date).Value = recordDate;
                            cmd.Parameters.Add("?", OleDbType.Date).Value = dateTimeNoMs;

                            cmd.Parameters.Add("?", OleDbType.Double).Value = L1MaxValue;
                            if (columnL2) cmd.Parameters.Add("?", OleDbType.Double).Value = L2MaxValue;
                            if (columnL3) cmd.Parameters.Add("?", OleDbType.Double).Value = L3MaxValue;
                            if (columnL4) cmd.Parameters.Add("?", OleDbType.Double).Value = L4MaxValue;

                            cmd.Parameters.Add("?", OleDbType.Double).Value = P01Value;
                            cmd.Parameters.Add("?", OleDbType.Double).Value = P02Value;
                            if (columnP3) cmd.Parameters.Add("?", OleDbType.Double).Value = P03Value;
                            if (columnP4) cmd.Parameters.Add("?", OleDbType.Double).Value = P04Value;

                            cmd.Parameters.Add("?", OleDbType.VarWChar).Value = cam1Result;
                            cmd.Parameters.Add("?", OleDbType.VarWChar).Value = status;
                            cmd.Parameters.Add("?", OleDbType.VarWChar).Value = txt_EmpCode.Text;

                            cmd.ExecuteNonQuery();
                        }

                        // -------------------- (2) UPSERT TBL_PART_RUNNING_SERIAL (only when OK) --------------------
                        if (isOk)
                        {
                            using (var cmd = dbCon.CreateCommand())
                            {
                                cmd.Transaction = tx;

                                // Try UPDATE first
                                cmd.CommandText =
                                    "UPDATE TBL_PART_RUNNING_SERIAL " +
                                    "SET TEST_DAY_LAST_DATE_TIME = ?, TRACEABILITY_CODE = ?, RUNNING_LOT_NUMBER = ? " +
                                    "WHERE PART_NUMBER = ? AND TEST_DAY_DATE = ?";

                                cmd.Parameters.Add("?", OleDbType.Date).Value = dateTimeNoMs;
                                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceabilityCode;
                                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = lotNo;
                                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = partNumber;
                                cmd.Parameters.Add("?", OleDbType.Date).Value = recordDate;

                                var affected = cmd.ExecuteNonQuery();

                                if (affected == 0)
                                {
                                    // INSERT if nothing updated
                                    cmd.Parameters.Clear();
                                    cmd.CommandText =
                                        "INSERT INTO TBL_PART_RUNNING_SERIAL " +
                                        "(PART_NUMBER, TEST_DAY_DATE, TEST_DAY_LAST_DATE_TIME, TRACEABILITY_CODE, RUNNING_LOT_NUMBER) " +
                                        "VALUES (?, ?, ?, ?, ?)";

                                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = partNumber;
                                    cmd.Parameters.Add("?", OleDbType.Date).Value = recordDate;
                                    cmd.Parameters.Add("?", OleDbType.Date).Value = dateTimeNoMs;
                                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceabilityCode;
                                    cmd.Parameters.Add("?", OleDbType.VarWChar).Value = lotNo;

                                    cmd.ExecuteNonQuery();
                                }
                            }
                        }

                        // If we reach here, BOTH succeeded → commit once
                        tx.Commit();
                    }
                    catch (Exception ex)
                    {
                        try { tx.Rollback(); } catch { /* ignore rollback errors */ }
                        MessageBox.Show("Failed to save testing data.\n\n" + ex.Message,
                                        "Database Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                        return;
                    }
                }
            }

            // Refresh UI after commit
            display_Data();
        }

        private DateTime GetDateWithoutMilliseconds(DateTime d)
        {
            return new DateTime(d.Year, d.Month, d.Day, d.Hour, d.Minute, d.Second);
        }

        private void resetDGVSpecData()
        {
            foreach (DataGridViewRow row in dGV_Spec.Rows)
            {
                row.Cells["ACTUAL"].Value = string.Empty;
                row.Cells["RESULT"].Value = string.Empty;
                row.Cells["RESULT"].Style.ForeColor = Color.Black;
            }
        }

        private void resetTestParameters()
        {
            messageLabel.Text = string.Empty;
            messageLabel.ForeColor = Color.Black;

            AUTO.BackColor = Color.DeepSkyBlue;
            HOME.BackColor = Color.DeepSkyBlue;
            PULL1.BackColor = Color.DeepSkyBlue;
            PULL2.BackColor = Color.DeepSkyBlue;
            TESTRESULT.BackColor = Color.DeepSkyBlue;

            CAM1STATUS.BackColor = Color.DeepSkyBlue;
            CAM1STATUS.Text = "CAMERA ONE STATUS";

            loadcell01Value = 0.0;
            loadcell02Value = 0.0;
            loadcell03Value = 0.0;
            loadcell04Value = 0.0;

            L1MaxValue = 0.0;
            L2MaxValue = 0.0;
            L3MaxValue = 0.0;
            L4MaxValue = 0.0;

            P01Value = 0.0;
            P02Value = 0.0;
            P03Value = 0.0;
            P04Value = 0.0;

            noOfValues = 0;
            failCounter = 0;
            passCounter = 0;

            rcvdTestRslt = false;
            cam1Result = string.Empty;
        }

        private void refreshFormForNextPart()
        {
            inputSensorsToReadList.Clear();
            endingNGCableValidated = false;

            dGV_Data.DataSource = null;
            resetScanResultCounters();
            dGV_Spec.DataSource = null;
            pictureBox_PartImage.Image = null;
            lbl_PartNameAndNumber.Text = string.Empty;

            foreach (DataRow row in mldDataTable.Rows)
            {
                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Visible = false;
                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().Text = row.Field<string>("MLD_LABEL_ID");
                this.Controls.Find(row.Field<string>("MLD_LABEL_ID"), true).FirstOrDefault().ForeColor = Color.Black;
            }
            mldDataTable.Clear();

            loadChart.Series["L1"].Points.Clear();
            loadChart.Series["L2"].Points.Clear();
            loadChart.Series["L3"].Points.Clear();
            loadChart.Series["L4"].Points.Clear();
            lengthChart.Series["P1"].Points.Clear();
            lengthChart.Series["P2"].Points.Clear();
            lengthChart.Series["P3"].Points.Clear();
            lengthChart.Series["P4"].Points.Clear();
            dataPointX = 0;

            btn_NextModel.Enabled = true;
            txt_ALC.Text = string.Empty;
            txt_EmpCode.Text = string.Empty;
            txt_EmpCode.ReadOnly = false;
            txt_EmpCode.Focus();
        }

        private void messageLabel_TextChanged(object sender, EventArgs e)
        {
            blink = false;
            if (messageLabel.Text.Length > 0)
                BlinkStatus();
        }

        private async void BlinkStatus()
        {
            string status = messageLabel.Text;
            blink = true;
            do
            {
                messageLabel.Visible = false;
                await Task.Delay(600);
                messageLabel.Visible = true;
                await Task.Delay(800);
            } while (blink);
        }

        private void display_Data()
        {
            dGV_Data.DataSource = null;

            if (columnL2) dGV_Data.Columns["L02"].Visible = true;
            if (columnL3) dGV_Data.Columns["L03"].Visible = true;
            if (columnL4) dGV_Data.Columns["L04"].Visible = true;
            if (columnP3) dGV_Data.Columns["P3"].Visible = true;
            if (columnP4) dGV_Data.Columns["P4"].Visible = true;

            using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            {
                dbCon.Open();

                string sql = "SELECT * FROM TBL_TEST_DATA " +
                             "WHERE TD_RECORD_DATE >= @dateStart AND TD_RECORD_DATE <= @dateEnd " +
                             "AND TD_PART_NUMBER = @partNumber AND TD_OVERALL_STATUS = 'OK' " +
                             "ORDER BY ID DESC";

                using (OleDbCommand cmd = new OleDbCommand(sql, dbCon))
                {
                    cmd.Parameters.AddWithValue("@dateStart", DateTime.Today);
                    cmd.Parameters.AddWithValue("@dateEnd", DateTime.Today);
                    cmd.Parameters.AddWithValue("@partNumber", partNumber);

                    DataTable dataTable = new DataTable();
                    using (OleDbDataAdapter adapter = new OleDbDataAdapter(cmd))
                    {
                        adapter.Fill(dataTable);
                    }

                    updateScanResultCounters(dataTable);

                    dGV_Data.AutoGenerateColumns = false;
                    dGV_Data.DataSource = dataTable;

                    // Row coloring (5 yellow, 5 white cycle)
                    int k = 1;
                    for (int j = dGV_Data.Rows.Count - 1; j >= 0; j--)
                    {
                        if (k >= 1 && k <= 5)
                            dGV_Data.Rows[j].DefaultCellStyle.BackColor = Color.FromArgb(255, 255, 153);
                        else
                            dGV_Data.Rows[j].DefaultCellStyle.BackColor = Color.White;

                        k++;
                        if (k == 11) k = 1;
                    }

                    dGV_Data.ClearSelection();
                }
            }

            dGV_Data.Refresh();
        }

        private void load_Graph()
        {
            //using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            {
                dbCon.Open();
                OleDbCommand command = new OleDbCommand("SELECT COUNT(*) FROM TBL_TEST_DATA WHERE TD_PART_NUMBER = '" + partNumber + "' AND TD_RECORD_DATE >= #" + DateTime.Today.ToShortDateString() + "# AND TD_RECORD_DATE <= #" + DateTime.Today.ToShortDateString() + "#", dbCon);
                int noOfRecords = (int)command.ExecuteScalar();

                OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT TOP 1000 ID, L1, L2, L3, L4, P1, P2, P3, P4 FROM TBL_TEST_DATA WHERE TD_PART_NUMBER = '" + partNumber + "' AND TD_RECORD_DATE >= #" + DateTime.Today.ToShortDateString() + "# AND TD_RECORD_DATE <= #" + DateTime.Today.ToShortDateString() + "# ORDER BY ID DESC", dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);
                dataTable = resort(dataTable, "ID", "ASC");

                int i = (noOfRecords > 1000) ? noOfRecords - 1000 : 0;
                foreach (DataRow row in dataTable.Rows)
                {
                    i++;

                    loadChart.Series["L1"].Points.AddXY(i, double.Parse(row.Field<string>("L1")));
                    if (columnL2) loadChart.Series["L2"].Points.AddXY(i, double.Parse(row.Field<string>("L2")));
                    if (columnL3) loadChart.Series["L3"].Points.AddXY(i, double.Parse(row.Field<string>("L3")));
                    if (columnL4) loadChart.Series["L4"].Points.AddXY(i, double.Parse(row.Field<string>("L4")));

                    lengthChart.Series["P1"].Points.AddXY(i, double.Parse(row.Field<string>("P1")));
                    lengthChart.Series["P2"].Points.AddXY(i, double.Parse(row.Field<string>("P2")));
                    if (columnP3) lengthChart.Series["P3"].Points.AddXY(i, double.Parse(row.Field<string>("P3")));
                    if (columnP4) lengthChart.Series["P4"].Points.AddXY(i, double.Parse(row.Field<string>("P4")));
                }
                dataPointX = i + 1;
            }
        }

        public static DataTable resort(DataTable dt, string colName, string direction)
        {
            dt.DefaultView.Sort = colName + " " + direction;
            return dt.DefaultView.ToTable();
        }

        private void getLotNumber()
        {
            using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            {
                string lotNumFromDB = string.Empty;
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT TOP 1 RUNNING_LOT_NUMBER FROM TBL_PART_RUNNING_SERIAL WHERE PART_NUMBER = '" + partNumber + "' AND TEST_DAY_DATE = #" + DateTime.Today.ToShortDateString() + "# ORDER BY RUNNING_LOT_NUMBER DESC", dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);

                foreach (DataRow row in dataTable.Rows)
                {
                    lotNumFromDB = row.Field<string>("RUNNING_LOT_NUMBER");
                    break;
                }
                lotNo = (!string.IsNullOrEmpty(lotNumFromDB) ? lotNumFromDB : "0");
            }
        }

        private void btn_NextModel_Click(object sender, EventArgs e)
        {
            if (MessageBox.Show("Do you really want to move on to a different part?", "Confirm Move", MessageBoxButtons.YesNo) == DialogResult.Yes)
            {
                breakLoop = true;
                btn_NextModel.Enabled = false;
                messageLabel.Text = "Please Validate NG Cable...";
                messageLabel.ForeColor = Color.Black;
                endingNGCableValidation = true;
                resetDGVSpecData();
                resetTestParameters();
                _writerTask = start_CheckAsync();
            }
        }

        private string BuildLogBookPrnTextFromCurrentValues(string logBookPrnFileContent, DateTime now)
        {
            if (string.IsNullOrEmpty(logBookPrnFileContent))
                throw new InvalidOperationException("PRN template (logBookPrnFileContent) is empty.");

            var s = logBookPrnFileContent;

            // Basic fields
            s = s.Replace("@alcCode@", txt_ALC.Text);
            s = s.Replace("@partNumber@", partNumber);

            // Date/time placeholders
            s = s.Replace("@ddMMyy@", now.ToString("ddMMyy", CultureInfo.InvariantCulture));
            s = s.Replace("@HH:mm:ss@", now.ToString("HH:mm:ss", CultureInfo.InvariantCulture));

            return s;
        }

        private async Task PrintLogBookLabelAsync(string prnContent)
        {
            // Temp file → raw print
            string tmpFileName = Path.Combine(Path.GetTempPath(), $"EOL_LOG_BOOK_LABEL_{Guid.NewGuid()}.prn");

            try
            {
                File.WriteAllText(tmpFileName, prnContent); // synchronous; when it returns, file is on disk
                Common.RawPrinterHelper.SendFileToPrinter(Constants.printerName, tmpFileName);
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Printing failed: {ex.Message}", "Print Error",
                                MessageBoxButtons.OK, MessageBoxIcon.Error);
                return; // bail early; no scan wait if we couldn't print
            }
            finally
            {
                // Clean up the temp file (spooler has already read it in SendFileToPrinter)
                try { if (File.Exists(tmpFileName)) File.Delete(tmpFileName); } catch { /* ignore */ }
            }
        }

        private string BuildPrnTextFromCurrentValues(DateTime now)
        {
            if (string.IsNullOrEmpty(prnFileContent))
                throw new InvalidOperationException("PRN template (prnFileContent) is empty.");

            string Fmt1(double v) => v.ToString("0.0", CultureInfo.InvariantCulture);
            string FmtSigned(double v) => (v >= 0 ? "+" : "") + v.ToString("0.00", CultureInfo.InvariantCulture);

            var s = prnFileContent;

            // Basic fields
            s = s.Replace("@alcCode@", txt_ALC.Text);
            s = s.Replace("@partNumber@", partNumber);
            s = s.Replace("@modelName@", modelName);
            s = s.Replace("@vendorCode@", vendorCode);
            s = s.Replace("@eoNumber@", eoNumber);
            s = s.Replace("@specialData@", specialData);
            s = s.Replace("@initialID@", initialID);
            s = s.Replace("@supplierSection@", supplierSection);
            s = s.Replace("@lotNo@", lotNo);
            s = s.Replace("@traceabilityCode@", traceabilityCode);

            // Load values
            s = s.Replace("@L1MaxValue@", Fmt1(L1MaxValue));
            s = s.Replace("@L2MaxValue@", Fmt1(L2MaxValue));
            s = s.Replace("@L3MaxValue@", Fmt1(L3MaxValue));
            s = s.Replace("@L4MaxValue@", Fmt1(L4MaxValue));

            // Length deltas (signed)
            s = s.Replace("@P01Value@", FmtSigned(P01Value));
            s = s.Replace("@P02Value@", FmtSigned(P02Value));
            s = s.Replace("@P03Value@", FmtSigned(P03Value));
            s = s.Replace("@P04Value@", FmtSigned(P04Value));

            // Date/time placeholders
            s = s.Replace("@ddMMyy@", now.ToString("ddMMyy", CultureInfo.InvariantCulture));
            s = s.Replace("@HH:mm:ss@", now.ToString("HH:mm:ss", CultureInfo.InvariantCulture));

            // Machine ID placeholders (you guaranteed 3 chars)
            s = s.Replace("@machineID@", machineID);
            s = s.Replace("@machineID_NoAlphabet@", machineID.Substring(2));

            return s;
        }

        private async Task PrintBarcodeLabelAsync(string prnText)
        {
            // Temp file → raw print
            string tmpFileName = Path.Combine(Path.GetTempPath(), $"EOL_LABEL_{Guid.NewGuid()}.prn");

            try
            {
                File.WriteAllText(tmpFileName, prnText); // synchronous; when it returns, file is on disk
                Common.RawPrinterHelper.SendFileToPrinter(Constants.printerName, tmpFileName);

                // Enable scan after dispatching print
                txt_PrintedLabelScanData.ReadOnly = false;
                txt_PrintedLabelScanData.Focus();
            }
            catch (Exception ex)
            {
                MessageBox.Show($"Printing failed: {ex.Message}", "Print Error",
                                MessageBoxButtons.OK, MessageBoxIcon.Error);
                return; // bail early; no scan wait if we couldn't print
            }
            finally
            {
                // Clean up the temp file (spooler has already read it in SendFileToPrinter)
                try { if (File.Exists(tmpFileName)) File.Delete(tmpFileName); } catch { /* ignore */ }
            }

            // ---- Wait for scanner input (bounded by printedLabelScanDataInput_WaitTime) ----
            sw.Start();
            try
            {
                while (sw.ElapsedMilliseconds < printedLabelScanDataInput_WaitTime && !printedLabelScanDataInput_Received)
                    await Task.Delay(10);
            }
            finally
            {
                sw.Reset();
            }

            // No scan received → set result = *** and pulse PLC alert if configured
            if (!printedLabelScanDataInput_Received)
            {
                txt_PrintedLabelScanData.ReadOnly = true;
                UpdateScanResult("***");

                if (!string.IsNullOrWhiteSpace(alertOnNoLabelScan))
                {
                    try
                    {
                        ushort coilAddress = Convert.ToUInt16(alertOnNoLabelScan.Substring(1), 16);
                        _modbusMaster.WriteSingleCoil((byte)slaveAddress, coilAddress, true);

                        // Fire-and-forget timer to turn alert off
                        _ = Task.Run(async () =>
                        {
                            try
                            {
                                await Task.Delay(alertOn_TimeInterval);
                                _modbusMaster.WriteSingleCoil((byte)slaveAddress, coilAddress, false);
                            }
                            catch { /* ignore background errors */ }
                        });
                    }
                    catch (Exception ex)
                    {
                        MessageBox.Show("PLC alert failed: " + ex.Message,
                                        "PLC Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                    }
                }
                else
                {
                    MessageBox.Show("Alert On No Label Scan text file is either missing or empty!!",
                                    "PLC No Label Scan Alert Error",
                                    MessageBoxButtons.OK, MessageBoxIcon.Error);
                }

                display_Data();
            }
        }

        private void UpdateScanResult(string rslt)
        {
            using (var dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText =
                    "UPDATE TBL_TEST_DATA " +
                    "SET TD_BARCODE_SCAN_RESULT = ? " +
                    "WHERE TD_PART_NUMBER = ? AND TD_TRACEABILITY_CODE = ? AND TD_BARCODE_SCAN_RESULT IS NULL";

                // Order MUST match the ? placeholders
                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = rslt?.Trim();
                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = partNumber?.Trim();
                cmd.Parameters.Add("?", OleDbType.VarWChar).Value = traceabilityCode?.Trim();

                dbCon.Open();
                cmd.ExecuteNonQuery();
            }
        }

        private void serialPort_L1_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell01Data = serialPort_L1.ReadLine();
            this.BeginInvoke(new EventHandler(UpdateL1MaxValue));
        }

        private void UpdateL1MaxValue(object sender, EventArgs e)
        {
            string[] tokens = loadcell01Data.Split(',');
            if (tokens.Length == 2)
            {
                double.TryParse(tokens[1], out loadcell01Value);
                if (loadcell01Value > L1MaxValue)
                    L1MaxValue = loadcell01Value;
            }
        }

        private void serialPort_L2_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell02Data = serialPort_L2.ReadLine();
            this.BeginInvoke(new EventHandler(UpdateL2MaxValue));
        }

        private void UpdateL2MaxValue(object sender, EventArgs e)
        {
            string[] tokens = loadcell02Data.Split(',');
            if (tokens.Length == 2)
            {
                double.TryParse(tokens[1], out loadcell02Value);
                if (loadcell02Value > L2MaxValue)
                    L2MaxValue = loadcell02Value;
            }
        }

        private void serialPort_L3_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell03Data = serialPort_L3.ReadLine();
            this.BeginInvoke(new EventHandler(UpdateL3MaxValue));
        }

        private void UpdateL3MaxValue(object sender, EventArgs e)
        {
            string[] tokens = loadcell03Data.Split(',');
            if (tokens.Length == 2)
            {
                double.TryParse(tokens[1], out loadcell03Value);
                if (loadcell03Value > L3MaxValue)
                    L3MaxValue = loadcell03Value;
            }
        }

        private void serialPort_L4_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell04Data = serialPort_L4.ReadLine();
            this.BeginInvoke(new EventHandler(UpdateL4MaxValue));
        }

        private void UpdateL4MaxValue(object sender, EventArgs e)
        {
            string[] tokens = loadcell04Data.Split(',');
            if (tokens.Length == 2)
            {
                double.TryParse(tokens[1], out loadcell04Value);
                if (loadcell04Value > L4MaxValue)
                    L4MaxValue = loadcell04Value;
            }
        }

        private void serialPort_LVDT_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            lvdtData = serialPort_LVDT.ReadLine();
            this.BeginInvoke(new EventHandler(UpdateLVDTValues));
        }

        private void UpdateLVDTValues(object sender, EventArgs e)
        {
            if (lvdtData.Length > 0)
            {
                string[] tokens = lvdtData.Split(',');
                if (tokens.Length > 1)
                {
                    if (int.Parse(tokens[1]) == 2)
                    {
                        double.TryParse(tokens[2], out P01Value);
                        double.TryParse(tokens[3].Substring(0, 5), out P02Value);
                        P01Value = P01Value / 100;
                        P02Value = P02Value / 100;
                        noOfValues = 2;
                    }
                    else if (int.Parse(tokens[1]) == 4)
                    {
                        double.TryParse(tokens[2], out P01Value);
                        double.TryParse(tokens[3], out P02Value);
                        double.TryParse(tokens[4], out P03Value);
                        double.TryParse(tokens[5].Substring(0, 5), out P04Value);
                        P01Value = P01Value / 100;
                        P02Value = P02Value / 100;
                        P03Value = P03Value / 100;
                        P04Value = P04Value / 100;
                        noOfValues = 4;
                    }
                }
            }
        }

        private void dGV_Spec_CellFormatting(object sender, DataGridViewCellFormattingEventArgs e)
        {
            if (e.ColumnIndex == 0)
                if (e.Value != null)
                {
                    e.Value = e.Value.ToString().ToUpper();
                    e.FormattingApplied = true;
                }
        }

        private async void TestConsole_FormClosing(object sender, FormClosingEventArgs e)
        {
            // Allow final close without interception
            if (_allowClose)
                return;

            // Prevent multiple execution
            if (_isClosingInProgress)
            {
                e.Cancel = true;
                return;
            }

            e.Cancel = true; // Take control of closing
            _isClosingInProgress = true;
            _isClosing = true;

            // 1. Stop writing loop
            rcvdTestRslt = true;
            breakLoop = true;
            keepWriting = false;

            try
            {
                // Wait briefly for loop to exit cleanly
                _writerTask?.Wait(500);
            }
            catch { }

            // 2. Mandatory ending label printing BEFORE exit (ONLY if starting label is printed)
            if (logBookStartingEntryLabelPrinted)
            {
                try
                {
                    var prnContent = BuildLogBookPrnTextFromCurrentValues(prnFileContent_LogBookEndingEntry, DateTime.Now);

                    await Task.Delay(Disk_Cache_Settle_TimeDelay);

                    await PrintLogBookLabelAsync(prnContent);

                    MessageBox.Show(
                        "Take the Printed Label and paste it in the Log Book as Ending Label.",
                        "Part Ending Label",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Information
                    );
                }
                catch (Exception ex)
                {
                    MessageBox.Show("Printing failed: " + ex.Message);
                    _isClosingInProgress = false;
                    return; // Do NOT close if mandatory step fails
                }
            }

            // When operator closes the test console for this part/day. If a partial lot exists, it prints lot label and records it.
            _lotService?.OnOperatorClose();

            if (!resetPLCOnFormClosing)
            {
                if (!string.IsNullOrWhiteSpace(programSelectionPLCAddress))
                {
                    resetPLCOnFormClosing = true;
                    ushort writePLCCoilAddress = (ushort)Convert.ToUInt32(programSelectionPLCAddress, 16);
                    _modbusMaster.WriteSingleCoil((byte)slaveAddress, writePLCCoilAddress, false);
                }
            }

            if (serialPort_LVDT.IsOpen || serialPort_L1.IsOpen || serialPort_L2.IsOpen || serialPort_L3.IsOpen || serialPort_L4.IsOpen || serialPort_Cam1.IsOpen || serialPort_Cam2.IsOpen)
            {
                Thread CloseDown = new Thread(new ThreadStart(CloseSerialPortsOnExit)); //close port in new thread to avoid hang
                CloseDown.Start(); //close port in new thread to avoid hang
            }
            else
            {
                // No ports open → allow clean final close
                _allowClose = true;
                _isClosingInProgress = false;

                this.Close();
            }
        }

        private void CloseSerialPortsOnExit()
        {
            try
            {
                if (serialPort_LVDT.IsOpen)
                {
                    serialPort_LVDT.DataReceived -= serialPort_LVDT_DataReceived;
                    serialPort_LVDT.Close();
                }

                if (serialPort_PLC.IsOpen)
                {
                    serialPort_PLC.Close();
                }

                if (serialPort_L1.IsOpen)
                {
                    serialPort_L1.DataReceived -= serialPort_L1_DataReceived;
                    serialPort_L1.Close();
                }

                if (serialPort_L2.IsOpen)
                {
                    serialPort_L2.DataReceived -= serialPort_L2_DataReceived;
                    serialPort_L2.Close();
                }

                if (serialPort_L3.IsOpen)
                {
                    serialPort_L3.DataReceived -= serialPort_L3_DataReceived;
                    serialPort_L3.Close();
                }

                if (serialPort_L4.IsOpen)
                {
                    serialPort_L4.DataReceived -= serialPort_L4_DataReceived;
                    serialPort_L4.Close();
                }

                if (serialPort_Cam1.IsOpen)
                {
                    serialPort_Cam1.Close();
                }

                if (serialPort_Cam2.IsOpen)
                {
                    serialPort_Cam2.Close();
                }
            }
            catch (Exception)
            {
                // Avoid blocking shutdown
                // Log instead if needed
                // MessageBox.Show("Serial Port Closing Error: " + ex.StackTrace); //catch any serial port closing error messages
            }

            // Safely close form from UI thread
            if (!IsDisposed && IsHandleCreated)
            {
                BeginInvoke(new Action(() =>
                {
                    // Allow final close without re-entering FormClosing logic
                    _allowClose = true;
                    _isClosingInProgress = false;

                    this.Close();
                }));
            }
        }

        private void ClosePort(SerialPort serialPort)
        {
            serialPort.DiscardInBuffer();
            serialPort.Close();
        }

        private async void txt_PrintedLabelScanData_TextChangedAsync(object sender, EventArgs e)
        {
            // Trigger only on first character typed
            if (txt_PrintedLabelScanData.Text.Length != 1 || txt_PrintedLabelScanData.ReadOnly)
                return;

            printedLabelScanDataInput_Received = true;

            // Wait for scanner to finish input
            await Task.Delay(printedLabelScanDataInput_TimeInterval);

            // Make textbox readonly to prevent re-entry
            txt_PrintedLabelScanData.ReadOnly = true;

            string scannedText = txt_PrintedLabelScanData.Text;

            if (scannedText.Contains(traceabilityCode))
            {
                UpdateScanResult("OK");
            }
            else
            {
                UpdateScanResult("NG");

                if (!string.IsNullOrWhiteSpace(alertOnPLCCoilAddress))
                {
                    ushort coilAddress = Convert.ToUInt16(alertOnPLCCoilAddress.Substring(1), 16);

                    _modbusMaster.WriteSingleCoil((byte)slaveAddress, coilAddress, true);

                    // Start timer in background to turn alert off
                    _ = Task.Run(async () =>
                    {
                        await Task.Delay(alertOn_TimeInterval);
                        _modbusMaster.WriteSingleCoil((byte)slaveAddress, coilAddress, false);
                    });
/*
                    MessageBox.Show(
                        "Barcode Scan found NG.\nDo NOT fix the Barcode Label to the part.\nPaste it on Production Log Book as NG.",
                        "Scan NG",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Warning
                    );
*/                }
                else
                {
                    MessageBox.Show("Alert On PLC Coil Address text file is either missing or empty!!", "PLC Alert Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                }
            }

            txt_PrintedLabelScanData.Text = string.Empty;
            display_Data();
            printedLabelScanDataInput_Received = false;
        }

        private void updateScanResultCounters(DataTable dt)
        {
            okCountLabel.Text = dt.AsEnumerable().Where(c => c["TD_BARCODE_SCAN_RESULT"].ToString() == "OK").ToList().Count.ToString();
            ngCountLabel.Text = dt.AsEnumerable().Where(c => c["TD_BARCODE_SCAN_RESULT"].ToString() == "NG").ToList().Count.ToString();
            invalidCountLabel.Text = dt.AsEnumerable().Where(c => c["TD_BARCODE_SCAN_RESULT"].ToString() == "***").ToList().Count.ToString();
            totalCountLabel.Text = dt.Rows.Count.ToString();
        }

        private void resetScanResultCounters()
        {
            okCountLabel.Text = string.Empty;
            ngCountLabel.Text = string.Empty;
            invalidCountLabel.Text = string.Empty;
            totalCountLabel.Text = string.Empty;
        }

        private void UpdateCurrentLotProgressUi()
        {
            if (_lotService == null)
                return;

            // Lot #
            labelLotNumberValue.Text = _lotService.CurrentLotLabelNumber.ToString();

            // Total OK for this part/day
            labelTotalOkValue.Text = _lotService.TotalOkForDay.ToString();

            // OK Count (current lot)
            int okInLot = _lotService.OkCountInCurrentLot;
            int lotSize = _lotService.LotSize;

            labelOkCountValue.Text = string.Format("{0} / {1}", okInLot, lotSize);

            // Progress bar
            if (lotSize > 0)
            {
                progressBarLot.Maximum = lotSize;
                progressBarLot.Value = Math.Min(okInLot, lotSize);
            }
            else
            {
                progressBarLot.Maximum = 1;
                progressBarLot.Value = 0;
            }

            // Start Code
            string startCode = _lotService.CurrentLotStartTraceCode;
            labelStartCodeValue.Text = string.IsNullOrEmpty(startCode) ? "-" : startCode;

            // Last OK
            string lastOk = _lotService.LastOkTraceCode;
            labelLastOkValue.Text = string.IsNullOrEmpty(lastOk) ? "-" : lastOk;
        }
    }
}
