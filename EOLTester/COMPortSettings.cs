using Modbus.Device;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Configuration;
using System.Data;
using System.Drawing;
using System.IO;
using System.IO.Ports;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class COMPortSettings : Form
    {
        //private string plcData;

        private string lvdtData;
        private double P01Value = 0.0;
        private double P02Value = 0.0;
        private double P03Value = 0.0;
        private double P04Value = 0.0;

        private int noOfValues;
        private string loadcell01Data;
        private string loadcell02Data;
        private string loadcell03Data;
        private string loadcell04Data;

        private string[] inputSensorsArray;
        private string[] processStatusArray;
        private string[] programSelectionArray;
        private string readReqStringIO = string.Empty;
        private string readReqStringMem = string.Empty;

        ModbusSerialMaster _modbusMaster;
        private int slaveAddress;

        public COMPortSettings()
        {
            InitializeComponent();
            getAvailablePorts();
            getAddresses();
            statusStrip1.Padding = new Padding(statusStrip1.Padding.Left, statusStrip1.Padding.Top, statusStrip1.Padding.Left, statusStrip1.Padding.Bottom);
        }

        public void getAvailablePorts()
        {
            String[] ports = SerialPort.GetPortNames();
            if (ports.Length > 0)
            {
                cb_COMPort_Lvdt.Items.AddRange(ports);
                cb_COMPort_Plc.Items.AddRange(ports);
                cb_COMPort_L1.Items.AddRange(ports);
                cb_COMPort_L2.Items.AddRange(ports);
                cb_COMPort_L3.Items.AddRange(ports);
                cb_COMPort_L4.Items.AddRange(ports);
                cb_COMPort_Cam1.Items.AddRange(ports);
                cb_COMPort_Cam2.Items.AddRange(ports);
            }
            else
            {
                MessageBox.Show("No Serial Ports available!!");
            }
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
                MessageBox.Show("Process Status text file is either missing or empty!!");

            string programselection = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "ProgramSelectionInPLC.txt"));
            if (programselection.Length > 0)
                programSelectionArray = programselection.Split(',');
            else
                MessageBox.Show("Program Selection text file is either missing or empty!!");
        }

        private void COMPortSettings_Load(object sender, EventArgs e)
        {
            //            lbl_MacID.Text = Common.Constants.machineID;

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["MACHINE_ID"] != null)
            {
                lbl_MacID.Text = settings["MACHINE_ID"].Value;
            }

            if (settings["COMPORT_LVDT"] != null && cb_COMPort_Lvdt.FindStringExact(settings["COMPORT_LVDT"].Value) != -1 && settings["BAUDRATE_LVDT"] != null)
            {
                cb_COMPort_Lvdt.SelectedIndex = cb_COMPort_Lvdt.FindStringExact(settings["COMPORT_LVDT"].Value);
                cb_BaudRate_Lvdt.SelectedIndex = cb_BaudRate_Lvdt.FindStringExact(settings["BAUDRATE_LVDT"].Value);
                if (serialPort_LVDT.IsOpen) ClosePort(serialPort_LVDT);
                OpenPort(serialPort_LVDT, cb_COMPort_Lvdt.Text, cb_BaudRate_Lvdt.Text);
            }

            if (settings["COMPORT_PLC"] != null && cb_COMPort_Plc.FindStringExact(settings["COMPORT_PLC"].Value) != -1 && settings["BAUDRATE_PLC"] != null && settings["STATION_ID_PLC"] != null)
            {
                cb_COMPort_Plc.SelectedIndex = cb_COMPort_Plc.FindStringExact(settings["COMPORT_PLC"].Value);
                cb_BaudRate_Plc.SelectedIndex = cb_BaudRate_Plc.FindStringExact(settings["BAUDRATE_PLC"].Value);
                txt_StationId.Text = settings["STATION_ID_PLC"].Value;
                if (serialPort_PLC.IsOpen) ClosePort(serialPort_PLC);
                OpenPort(serialPort_PLC, cb_COMPort_Plc.Text, cb_BaudRate_Plc.Text);

                _modbusMaster = ModbusSerialMaster.CreateRtu(serialPort_PLC);
                _modbusMaster.Transport.ReadTimeout = 500;
                _modbusMaster.Transport.WriteTimeout = 500;
                _modbusMaster.Transport.Retries = 0;
            }

            if (settings["COMPORT_LOADCELL_01"] != null && cb_COMPort_L1.FindStringExact(settings["COMPORT_LOADCELL_01"].Value) != -1 && settings["BAUDRATE_LOADCELL_01"] != null)
            {
                cb_COMPort_L1.SelectedIndex = cb_COMPort_L1.FindStringExact(settings["COMPORT_LOADCELL_01"].Value);
                cb_BaudRate_L1.SelectedIndex = cb_BaudRate_L1.FindStringExact(settings["BAUDRATE_LOADCELL_01"].Value);
                if (serialPort_L1.IsOpen) ClosePort(serialPort_L1);
                OpenPort(serialPort_L1, cb_COMPort_L1.Text, cb_BaudRate_L1.Text);
            }

            if (settings["COMPORT_LOADCELL_02"] != null && cb_COMPort_L2.FindStringExact(settings["COMPORT_LOADCELL_02"].Value) != -1 && settings["BAUDRATE_LOADCELL_02"] != null)
            {
                cb_COMPort_L2.SelectedIndex = cb_COMPort_L2.FindStringExact(settings["COMPORT_LOADCELL_02"].Value);
                cb_BaudRate_L2.SelectedIndex = cb_BaudRate_L2.FindStringExact(settings["BAUDRATE_LOADCELL_02"].Value);
                if (serialPort_L2.IsOpen) ClosePort(serialPort_L2);
                OpenPort(serialPort_L2, cb_COMPort_L2.Text, cb_BaudRate_L2.Text);
            }

            if (settings["COMPORT_LOADCELL_03"] != null && cb_COMPort_L3.FindStringExact(settings["COMPORT_LOADCELL_03"].Value) != -1 && settings["BAUDRATE_LOADCELL_03"] != null)
            {
                cb_COMPort_L3.SelectedIndex = cb_COMPort_L3.FindStringExact(settings["COMPORT_LOADCELL_03"].Value);
                cb_BaudRate_L3.SelectedIndex = cb_BaudRate_L3.FindStringExact(settings["BAUDRATE_LOADCELL_03"].Value);
                if (serialPort_L3.IsOpen) ClosePort(serialPort_L3);
                OpenPort(serialPort_L3, cb_COMPort_L3.Text, cb_BaudRate_L3.Text);
            }

            if (settings["COMPORT_LOADCELL_04"] != null && cb_COMPort_L4.FindStringExact(settings["COMPORT_LOADCELL_04"].Value) != -1 && settings["BAUDRATE_LOADCELL_04"] != null)
            {
                cb_COMPort_L4.SelectedIndex = cb_COMPort_L4.FindStringExact(settings["COMPORT_LOADCELL_04"].Value);
                cb_BaudRate_L4.SelectedIndex = cb_BaudRate_L4.FindStringExact(settings["BAUDRATE_LOADCELL_04"].Value);
                if (serialPort_L4.IsOpen) ClosePort(serialPort_L4);
                OpenPort(serialPort_L4, cb_COMPort_L4.Text, cb_BaudRate_L4.Text);
            }

            if (settings["COMPORT_CAM_01"] != null && cb_COMPort_Cam1.FindStringExact(settings["COMPORT_CAM_01"].Value) != -1 && settings["BAUDRATE_CAM_01"] != null)
            {
                cb_COMPort_Cam1.SelectedIndex = cb_COMPort_Cam1.FindStringExact(settings["COMPORT_CAM_01"].Value);
                cb_BaudRate_Cam1.SelectedIndex = cb_BaudRate_Cam1.FindStringExact(settings["BAUDRATE_CAM_01"].Value);
                if (serialPort_Cam1.IsOpen) ClosePort(serialPort_Cam1);
                OpenPort(serialPort_Cam1, cb_COMPort_Cam1.Text, cb_BaudRate_Cam1.Text);
            }

            if (settings["COMPORT_CAM_02"] != null && cb_COMPort_Cam2.FindStringExact(settings["COMPORT_CAM_02"].Value) != -1 && settings["BAUDRATE_CAM_02"] != null)
            {
                cb_COMPort_Cam2.SelectedIndex = cb_COMPort_Cam2.FindStringExact(settings["COMPORT_CAM_02"].Value);
                cb_BaudRate_Cam2.SelectedIndex = cb_BaudRate_Cam2.FindStringExact(settings["BAUDRATE_CAM_02"].Value);
                if (serialPort_Cam2.IsOpen) ClosePort(serialPort_Cam2);
                OpenPort(serialPort_Cam2, cb_COMPort_Cam2.Text, cb_BaudRate_Cam2.Text);
            }

            if (settings["SCREEN_SIZE"] != null)
            {
                numericUpDown_ScreenSize.Value = Decimal.Parse(settings["SCREEN_SIZE"].Value);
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

        private void btn_Edit_Click(object sender, EventArgs e)
        {
            cb_COMPort_Lvdt.Enabled = true;
            cb_COMPort_Plc.Enabled = true;
            cb_COMPort_L1.Enabled = true;
            cb_COMPort_L2.Enabled = true;
            cb_COMPort_L3.Enabled = true;
            cb_COMPort_L4.Enabled = true;
            cb_COMPort_Cam1.Enabled = true;
            cb_COMPort_Cam2.Enabled = true;

            cb_BaudRate_Lvdt.Enabled = true;
            cb_BaudRate_Plc.Enabled = true;
            cb_BaudRate_L1.Enabled = true;
            cb_BaudRate_L2.Enabled = true;
            cb_BaudRate_L3.Enabled = true;
            cb_BaudRate_L4.Enabled = true;
            cb_BaudRate_Cam1.Enabled = true;
            cb_BaudRate_Cam2.Enabled = true;

            txt_StationId.Enabled = true;

            numericUpDown_ScreenSize.Enabled = true;

            btn_Edit.Enabled = false;
            btn_Reset.Enabled = true;
            btn_Save.Enabled = true;
        }

        private void btn_Save_Click(object sender, EventArgs e)
        {
            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            // LVDT Settings
            if (settings["COMPORT_LVDT"] == null)
                settings.Add("COMPORT_LVDT", cb_COMPort_Lvdt.Text);
            else
                settings["COMPORT_LVDT"].Value = cb_COMPort_Lvdt.Text;

            if (settings["BAUDRATE_LVDT"] == null)
                settings.Add("BAUDRATE_LVDT", cb_BaudRate_Lvdt.Text);
            else
                settings["BAUDRATE_LVDT"].Value = cb_BaudRate_Lvdt.Text;

            // PLC Settings
            if (settings["COMPORT_PLC"] == null)
                settings.Add("COMPORT_PLC", cb_COMPort_Plc.Text);
            else
                settings["COMPORT_PLC"].Value = cb_COMPort_Plc.Text;

            if (settings["BAUDRATE_PLC"] == null)
                settings.Add("BAUDRATE_PLC", cb_BaudRate_Plc.Text);
            else
                settings["BAUDRATE_PLC"].Value = cb_BaudRate_Plc.Text;

            if (settings["STATION_ID_PLC"] == null)
                settings.Add("STATION_ID_PLC", txt_StationId.Text);
            else
                settings["STATION_ID_PLC"].Value = txt_StationId.Text;

            // LOAD CELL 01 Settings
            if (settings["COMPORT_LOADCELL_01"] == null)
                settings.Add("COMPORT_LOADCELL_01", cb_COMPort_L1.Text);
            else
                settings["COMPORT_LOADCELL_01"].Value = cb_COMPort_L1.Text;

            if (settings["BAUDRATE_LOADCELL_01"] == null)
                settings.Add("BAUDRATE_LOADCELL_01", cb_BaudRate_L1.Text);
            else
                settings["BAUDRATE_LOADCELL_01"].Value = cb_BaudRate_L1.Text;

            // LOAD CELL 02 Settings
            if (settings["COMPORT_LOADCELL_02"] == null)
                settings.Add("COMPORT_LOADCELL_02", cb_COMPort_L2.Text);
            else
                settings["COMPORT_LOADCELL_02"].Value = cb_COMPort_L2.Text;

            if (settings["BAUDRATE_LOADCELL_02"] == null)
                settings.Add("BAUDRATE_LOADCELL_02", cb_BaudRate_L2.Text);
            else
                settings["BAUDRATE_LOADCELL_02"].Value = cb_BaudRate_L2.Text;

            // LOAD CELL 03 Settings
            if (settings["COMPORT_LOADCELL_03"] == null)
                settings.Add("COMPORT_LOADCELL_03", cb_COMPort_L3.Text);
            else
                settings["COMPORT_LOADCELL_03"].Value = cb_COMPort_L3.Text;

            if (settings["BAUDRATE_LOADCELL_03"] == null)
                settings.Add("BAUDRATE_LOADCELL_03", cb_BaudRate_L3.Text);
            else
                settings["BAUDRATE_LOADCELL_03"].Value = cb_BaudRate_L3.Text;

            // LOAD CELL 04 Settings
            if (settings["COMPORT_LOADCELL_04"] == null)
                settings.Add("COMPORT_LOADCELL_04", cb_COMPort_L4.Text);
            else
                settings["COMPORT_LOADCELL_04"].Value = cb_COMPort_L4.Text;

            if (settings["BAUDRATE_LOADCELL_04"] == null)
                settings.Add("BAUDRATE_LOADCELL_04", cb_BaudRate_L4.Text);
            else
                settings["BAUDRATE_LOADCELL_04"].Value = cb_BaudRate_L4.Text;

            // CAM 01 Settings
            if (settings["COMPORT_CAM_01"] == null)
                settings.Add("COMPORT_CAM_01", cb_COMPort_Cam1.Text);
            else
                settings["COMPORT_CAM_01"].Value = cb_COMPort_Cam1.Text;

            if (settings["BAUDRATE_CAM_01"] == null)
                settings.Add("BAUDRATE_CAM_01", cb_BaudRate_Cam1.Text);
            else
                settings["BAUDRATE_CAM_01"].Value = cb_BaudRate_Cam1.Text;

            // CAM 02 Settings
            if (settings["COMPORT_CAM_02"] == null)
                settings.Add("COMPORT_CAM_02", cb_COMPort_Cam2.Text);
            else
                settings["COMPORT_CAM_02"].Value = cb_COMPort_Cam2.Text;

            if (settings["BAUDRATE_CAM_02"] == null)
                settings.Add("BAUDRATE_CAM_02", cb_BaudRate_Cam2.Text);
            else
                settings["BAUDRATE_CAM_02"].Value = cb_BaudRate_Cam2.Text;

            // MONITOR/SCREEN Size Setting
            if (settings["SCREEN_SIZE"] == null)
                settings.Add("SCREEN_SIZE", numericUpDown_ScreenSize.Value.ToString());
            else
                settings["SCREEN_SIZE"].Value = numericUpDown_ScreenSize.Value.ToString();

            configSettings.Save(ConfigurationSaveMode.Full, true);
            ConfigurationManager.RefreshSection("appSettings");

            cb_COMPort_Lvdt.Enabled = false;
            cb_COMPort_Plc.Enabled = false;
            cb_COMPort_L1.Enabled = false;
            cb_COMPort_L2.Enabled = false;
            cb_COMPort_L3.Enabled = false;
            cb_COMPort_L4.Enabled = false;
            cb_COMPort_Cam1.Enabled = false;
            cb_COMPort_Cam2.Enabled = false;

            cb_BaudRate_Lvdt.Enabled = false;
            cb_BaudRate_Plc.Enabled = false;
            cb_BaudRate_L1.Enabled = false;
            cb_BaudRate_L2.Enabled = false;
            cb_BaudRate_L3.Enabled = false;
            cb_BaudRate_L4.Enabled = false;
            cb_BaudRate_Cam1.Enabled = false;
            cb_BaudRate_Cam2.Enabled = false;

            txt_StationId.Enabled = false;

            numericUpDown_ScreenSize.Enabled = false;

            btn_Edit.Enabled = true;
            btn_Reset.Enabled = false;
            btn_Save.Enabled = false;
        }

        private void serialPort_LVDT_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            lvdtData = serialPort_LVDT.ReadLine();

            if (lvdtData.Length > 0)
            {
                string[] tokens = lvdtData.Split(',');
                if (tokens.Length > 1)
                {
                    if (int.Parse(tokens[1]) == 2)
                    {
                        noOfValues = 2;
                        double.TryParse(tokens[2], out P01Value);
                        double.TryParse(tokens[3].Substring(0, 5), out P02Value);
                    }
                    else if (int.Parse(tokens[1]) == 4)
                    {
                        noOfValues = 4;
                        double.TryParse(tokens[2], out P01Value);
                        double.TryParse(tokens[3], out P02Value);
                        double.TryParse(tokens[4], out P03Value);
                        double.TryParse(tokens[5].Substring(0, 5), out P04Value);
                    }
                    else
                    {
                        MessageBox.Show("Improper received String...");
                    }
                    this.BeginInvoke(new EventHandler(showLVDTData));
                }
                else
                {
                    MessageBox.Show("Incorrectly received data...");
                }
            }
            else
            {
                MessageBox.Show("No Data...");
            }
        }

        private void showLVDTData(object sender, EventArgs e)
        {
            if (noOfValues == 2 || noOfValues == 4)
            {
                if (P01Value != 0) txt_P01.Text = (P01Value / 100).ToString();
                else txt_P01.Text = P01Value.ToString();

                if (P02Value != 0) txt_P02.Text = (P02Value / 100).ToString();
                else txt_P02.Text = P02Value.ToString();

                if (noOfValues == 4)
                {
                    if (P03Value != 0) txt_P03.Text = (P03Value / 100).ToString();
                    else txt_P03.Text = P03Value.ToString();

                    if (P04Value != 0) txt_P04.Text = (P04Value / 100).ToString();
                    else txt_P04.Text = P04Value.ToString();
                }

                this.Refresh();
            }
        }

        private void serialPort_L1_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell01Data = serialPort_L1.ReadLine();
            //string[] tokens = loadcell01Data.Split(',');
            //if (tokens.Length == 3)
            //{
            //    double.TryParse(tokens[2], out loadcell01Value);
            //    this.BeginInvoke(new EventHandler(showLoadcell01Data));
            //}
            this.BeginInvoke(new EventHandler(showLoadcell01Data));
        }

        private void showLoadcell01Data(object sender, EventArgs e)
        {
            //txt_L1.Text += loadcell01Value.ToString();
            //txt_L1.Text += loadcell01Data;
            //txt_L1.Text += "\n";
            txt_L1.AppendText(loadcell01Data);
            txt_L1.AppendText(Environment.NewLine);
        }

        private void serialPort_L2_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell02Data = serialPort_L2.ReadLine();
            //string[] tokens = loadcell02Data.Split(',');
            //if (tokens.Length == 3)
            //{
            //    double.TryParse(tokens[2], out loadcell02Value);
            //    this.BeginInvoke(new EventHandler(showLoadcell02Data));
            //}
            this.BeginInvoke(new EventHandler(showLoadcell02Data));
        }

        private void showLoadcell02Data(object sender, EventArgs e)
        {
            //txt_L2.Text += loadcell02Value.ToString();
            txt_L2.AppendText(loadcell02Data);
            txt_L2.AppendText(Environment.NewLine);
        }

        private void serialPort_L3_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell03Data = serialPort_L3.ReadLine();
            //string[] tokens = loadcell03Data.Split(',');
            //if (tokens.Length == 3)
            //{
            //    double.TryParse(tokens[2], out loadcell03Value);
            //    this.BeginInvoke(new EventHandler(showLoadcell03Data));
            //}
            this.BeginInvoke(new EventHandler(showLoadcell03Data));
        }

        private void showLoadcell03Data(object sender, EventArgs e)
        {
            //txt_L3.Text += loadcell03Value.ToString();
            txt_L3.AppendText(loadcell03Data);
            txt_L3.AppendText(Environment.NewLine);
        }

        private void serialPort_L4_DataReceived(object sender, SerialDataReceivedEventArgs e)
        {
            loadcell04Data = serialPort_L4.ReadLine();
            //string[] tokens = loadcell04Data.Split(',');
            //if (tokens.Length == 3)
            //{
            //    double.TryParse(tokens[2], out loadcell04Value);
            //    this.BeginInvoke(new EventHandler(showLoadcell04Data));
            //}
            this.BeginInvoke(new EventHandler(showLoadcell04Data));
        }

        private void showLoadcell04Data(object sender, EventArgs e)
        {
            //txt_L4.Text += loadcell04Value.ToString();
            txt_L4.AppendText(loadcell04Data);
            txt_L4.AppendText(Environment.NewLine);
        }

        private void cb_COMPort_Lvdt_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Lvdt.SelectedIndex != -1 && cb_BaudRate_Lvdt.SelectedIndex != -1)
            {
                if (serialPort_LVDT.IsOpen) ClosePort(serialPort_LVDT);
                OpenPort(serialPort_LVDT, cb_COMPort_Lvdt.Text, cb_BaudRate_Lvdt.Text);
            }
        }

        private void cb_BaudRate_Lvdt_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Lvdt.SelectedIndex != -1 && cb_BaudRate_Lvdt.SelectedIndex != -1)
            {
                if (serialPort_LVDT.IsOpen) ClosePort(serialPort_LVDT);
                OpenPort(serialPort_LVDT, cb_COMPort_Lvdt.Text, cb_BaudRate_Lvdt.Text);
            }
        }

        private void cb_COMPort_Plc_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Plc.SelectedIndex != -1 && cb_BaudRate_Plc.SelectedIndex != -1)
            {
                if (serialPort_PLC.IsOpen)
                {
                    _modbusMaster.Dispose();
                    _modbusMaster = null;

                    ClosePort(serialPort_PLC);
                }
                OpenPort(serialPort_PLC, cb_COMPort_Plc.Text, cb_BaudRate_Plc.Text);

                _modbusMaster = ModbusSerialMaster.CreateRtu(serialPort_PLC);
                _modbusMaster.Transport.ReadTimeout = 500;
                _modbusMaster.Transport.WriteTimeout = 500;
                _modbusMaster.Transport.Retries = 0;
            }
        }

        private void cb_BaudRate_Plc_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Plc.SelectedIndex != -1 && cb_BaudRate_Plc.SelectedIndex != -1)
            {
                if (serialPort_PLC.IsOpen)
                {
                    _modbusMaster.Dispose();
                    _modbusMaster = null;

                    ClosePort(serialPort_PLC);
                }
                OpenPort(serialPort_PLC, cb_COMPort_Plc.Text, cb_BaudRate_Plc.Text);

                _modbusMaster = ModbusSerialMaster.CreateRtu(serialPort_PLC);
                _modbusMaster.Transport.ReadTimeout = 500;
                _modbusMaster.Transport.WriteTimeout = 500;
                _modbusMaster.Transport.Retries = 0;
            }
        }

        private void cb_COMPort_L1_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L1.SelectedIndex != -1 && cb_BaudRate_L1.SelectedIndex != -1)
            {
                if (serialPort_L1.IsOpen) ClosePort(serialPort_L1);
                OpenPort(serialPort_L1, cb_COMPort_L1.Text, cb_BaudRate_L1.Text);
            }
        }

        private void cb_BaudRate_L1_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L1.SelectedIndex != -1 && cb_BaudRate_L1.SelectedIndex != -1)
            {
                if (serialPort_L1.IsOpen) ClosePort(serialPort_L1);
                OpenPort(serialPort_L1, cb_COMPort_L1.Text, cb_BaudRate_L1.Text);
            }
        }

        private void cb_COMPort_L2_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L2.SelectedIndex != -1 && cb_BaudRate_L2.SelectedIndex != -1)
            {
                if (serialPort_L2.IsOpen) ClosePort(serialPort_L2);
                OpenPort(serialPort_L2, cb_COMPort_L2.Text, cb_BaudRate_L2.Text);
            }
        }

        private void cb_BaudRate_L2_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L2.SelectedIndex != -1 && cb_BaudRate_L2.SelectedIndex != -1)
            {
                if (serialPort_L2.IsOpen) ClosePort(serialPort_L2);
                OpenPort(serialPort_L2, cb_COMPort_L2.Text, cb_BaudRate_L2.Text);
            }
        }

        private void cb_COMPort_L3_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L3.SelectedIndex != -1 && cb_BaudRate_L3.SelectedIndex != -1)
            {
                if (serialPort_L3.IsOpen) ClosePort(serialPort_L3);
                OpenPort(serialPort_L3, cb_COMPort_L3.Text, cb_BaudRate_L3.Text);
            }
        }

        private void cb_BaudRate_L3_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L3.SelectedIndex != -1 && cb_BaudRate_L3.SelectedIndex != -1)
            {
                if (serialPort_L3.IsOpen) ClosePort(serialPort_L3);
                OpenPort(serialPort_L3, cb_COMPort_L3.Text, cb_BaudRate_L3.Text);
            }
        }

        private void cb_COMPort_L4_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L4.SelectedIndex != -1 && cb_BaudRate_L4.SelectedIndex != -1)
            {
                if (serialPort_L4.IsOpen) ClosePort(serialPort_L4);
                OpenPort(serialPort_L4, cb_COMPort_L4.Text, cb_BaudRate_L4.Text);
            }
        }

        private void cb_BaudRate_L4_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_L4.SelectedIndex != -1 && cb_BaudRate_L4.SelectedIndex != -1)
            {
                if (serialPort_L4.IsOpen) ClosePort(serialPort_L4);
                OpenPort(serialPort_L4, cb_COMPort_L4.Text, cb_BaudRate_L4.Text);
            }
        }

        private void cb_COMPort_Cam1_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Cam1.SelectedIndex != -1 && cb_BaudRate_Cam1.SelectedIndex != -1)
            {
                if (serialPort_Cam1.IsOpen) ClosePort(serialPort_Cam1);
                OpenPort(serialPort_Cam1, cb_COMPort_Cam1.Text, cb_BaudRate_Cam1.Text);
            }
        }

        private void cb_BaudRate_Cam1_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Cam1.SelectedIndex != -1 && cb_BaudRate_Cam1.SelectedIndex != -1)
            {
                if (serialPort_Cam1.IsOpen) ClosePort(serialPort_Cam1);
                OpenPort(serialPort_Cam1, cb_COMPort_Cam1.Text, cb_BaudRate_Cam1.Text);
            }
        }

        private void cb_COMPort_Cam2_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Cam2.SelectedIndex != -1 && cb_BaudRate_Cam2.SelectedIndex != -1)
            {
                if (serialPort_Cam2.IsOpen) ClosePort(serialPort_Cam2);
                OpenPort(serialPort_Cam2, cb_COMPort_Cam2.Text, cb_BaudRate_Cam2.Text);
            }
        }

        private void cb_BaudRate_Cam2_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_COMPort_Cam2.SelectedIndex != -1 && cb_BaudRate_Cam2.SelectedIndex != -1)
            {
                if (serialPort_Cam2.IsOpen) ClosePort(serialPort_Cam2);
                OpenPort(serialPort_Cam2, cb_COMPort_Cam2.Text, cb_BaudRate_Cam2.Text);
            }
        }

        private void btn_Reset_Click(object sender, EventArgs e)
        {
            cb_COMPort_Lvdt.SelectedIndex = -1;
            cb_COMPort_Plc.SelectedIndex = -1;
            cb_COMPort_L1.SelectedIndex = -1;
            cb_COMPort_L2.SelectedIndex = -1;
            cb_COMPort_L3.SelectedIndex = -1;
            cb_COMPort_L4.SelectedIndex = -1;
            cb_COMPort_Cam1.SelectedIndex = -1;
            cb_COMPort_Cam2.SelectedIndex = -1;

            cb_BaudRate_Lvdt.SelectedIndex = -1;
            cb_BaudRate_Plc.SelectedIndex = -1;
            cb_BaudRate_L1.SelectedIndex = -1;
            cb_BaudRate_L2.SelectedIndex = -1;
            cb_BaudRate_L3.SelectedIndex = -1;
            cb_BaudRate_L4.SelectedIndex = -1;
            cb_BaudRate_Cam1.SelectedIndex = -1;
            cb_BaudRate_Cam2.SelectedIndex = -1;

            txt_StationId.Text = string.Empty;

            numericUpDown_ScreenSize.Value = 0.0M;

            if (serialPort_LVDT.IsOpen) ClosePort(serialPort_LVDT);
            if (serialPort_PLC.IsOpen)
            {
                _modbusMaster.Dispose();
                _modbusMaster = null;

                ClosePort(serialPort_PLC);
            }
            if (serialPort_L1.IsOpen) ClosePort(serialPort_L1);
            if (serialPort_L2.IsOpen) ClosePort(serialPort_L2);
            if (serialPort_L3.IsOpen) ClosePort(serialPort_L3);
            if (serialPort_L4.IsOpen) ClosePort(serialPort_L4);
            if (serialPort_Cam1.IsOpen) ClosePort(serialPort_Cam1);
            if (serialPort_Cam2.IsOpen) ClosePort(serialPort_Cam2);

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["COMPORT_LVDT"] != null) settings.Remove("COMPORT_LVDT");
            if (settings["COMPORT_PLC"] != null) settings.Remove("COMPORT_PLC");
            if (settings["COMPORT_LOADCELL_01"] != null) settings.Remove("COMPORT_LOADCELL_01");
            if (settings["COMPORT_LOADCELL_02"] != null) settings.Remove("COMPORT_LOADCELL_02");
            if (settings["COMPORT_LOADCELL_03"] != null) settings.Remove("COMPORT_LOADCELL_03");
            if (settings["COMPORT_LOADCELL_04"] != null) settings.Remove("COMPORT_LOADCELL_04");
            if (settings["COMPORT_CAM_01"] != null) settings.Remove("COMPORT_CAM_01");
            if (settings["COMPORT_CAM_02"] != null) settings.Remove("COMPORT_CAM_02");

            if (settings["BAUDRATE_LVDT"] != null) settings.Remove("BAUDRATE_LVDT");
            if (settings["BAUDRATE_PLC"] != null) settings.Remove("BAUDRATE_PLC");
            if (settings["BAUDRATE_LOADCELL_01"] != null) settings.Remove("BAUDRATE_LOADCELL_01");
            if (settings["BAUDRATE_LOADCELL_02"] != null) settings.Remove("BAUDRATE_LOADCELL_02");
            if (settings["BAUDRATE_LOADCELL_03"] != null) settings.Remove("BAUDRATE_LOADCELL_03");
            if (settings["BAUDRATE_LOADCELL_04"] != null) settings.Remove("BAUDRATE_LOADCELL_04");
            if (settings["BAUDRATE_CAM_01"] != null) settings.Remove("BAUDRATE_CAM_01");
            if (settings["BAUDRATE_CAM_02"] != null) settings.Remove("BAUDRATE_CAM_02");

            if (settings["STATION_ID_PLC"] != null) settings.Remove("STATION_ID_PLC");

            if (settings["SCREEN_SIZE"] != null) settings.Remove("SCREEN_SIZE");
        }

        private void COMPortSettings_FormClosing(object sender, FormClosingEventArgs e)
        {
            if (serialPort_LVDT.IsOpen || serialPort_PLC.IsOpen || serialPort_L1.IsOpen || serialPort_L2.IsOpen || serialPort_L3.IsOpen || serialPort_L4.IsOpen || serialPort_Cam1.IsOpen || serialPort_Cam2.IsOpen)
            {
                e.Cancel = true; //cancel the fom closing
                Thread CloseDown = new Thread(new ThreadStart(CloseSerialPortsOnExit)); //close port in new thread to avoid hang
                CloseDown.Start(); //close port in new thread to avoid hang
            }
        }

        private void CloseSerialPortsOnExit()
        {
            try
            {
                serialPort_LVDT.Close();
                //_modbusMaster.Dispose();
                //_modbusMaster = null;
                serialPort_PLC.Close();
                serialPort_L1.Close();
                serialPort_L2.Close();
                serialPort_L3.Close();
                serialPort_L4.Close();
                serialPort_Cam1.Close();
                serialPort_Cam2.Close();

                Task.Delay(5000);
            }
            catch (Exception ex)
            {
                MessageBox.Show(ex.Message); //catch any serial port closing error messages
            }
            this.Invoke(new EventHandler(NowClose)); //now close back in the main thread
        }

        private void NowClose(object sender, EventArgs e)
        {
            this.Close(); //now close the form
        }

        private void ClosePort(SerialPort serialPort)
        {
            // Close Port...
            serialPort.DiscardInBuffer();
            serialPort.Close();
        }

        private void btn_Test_L1_Click(object sender, EventArgs e)
        {
            serialPort_L1.Write("ID01P");
        }

        private void btn_Test_L2_Click(object sender, EventArgs e)
        {
            serialPort_L2.Write("ID01P");
        }

        private void btn_Test_L3_Click(object sender, EventArgs e)
        {
            serialPort_L3.Write("ID01P");
        }

        private void btn_Test_L4_Click(object sender, EventArgs e)
        {
            serialPort_L4.Write("ID01P");
        }

        private void txt_StationId_KeyPress(object sender, KeyPressEventArgs e)
        {
            if (char.IsDigit(e.KeyChar) || char.IsControl(e.KeyChar))
                e.Handled = false; //Do not reject the input
            else
                e.Handled = true; //Reject the input
        }

        private void ReadCoils(string[] addresses)
        {
            foreach (string address in addresses)
            {
                //MessageBox.Show("Address as in Notepad = " + address);
                ushort i = (ushort)Convert.ToUInt32(address.Substring(1), 16);
                //MessageBox.Show("Station Id = " + slaveAddress + "Reading Address = " + i);
                bool[] result = _modbusMaster.ReadCoils((byte)slaveAddress, i, 1);
                foreach (bool item in result)
                {
                    if (item)
                    {
                        txt_Rx_PLC.AppendText(address + " -->  ON");
                    }
                    else
                    {
                        txt_Rx_PLC.AppendText(address + " -->  OFF");
                    }
                    txt_Rx_PLC.AppendText(Environment.NewLine);
                }
            }
        }

        private void ReadInputs(string[] addresses)
        {
            foreach(string address in addresses)
            {
                ushort i = (ushort)Convert.ToUInt32(address.Substring(1), 16);
                bool[] result = _modbusMaster.ReadInputs((byte)slaveAddress, i, 1);
                foreach (bool item in result)
                {
                    if (item)
                    {
                        txt_Rx_PLC.AppendText(address + " -->  ON");
                    }
                    else
                    {
                        txt_Rx_PLC.AppendText(address + " -->  OFF");
                    }
                    txt_Rx_PLC.AppendText(Environment.NewLine);
                }
            }
        }

        private void btn_Test_PLC_Click(object sender, EventArgs e)
        {
            txt_Rx_PLC.Text = string.Empty;
            //MessageBox.Show("Station Id = " + txt_StationId.Text + "COM Port = " + cb_COMPort_Plc.Text + "BAUD Rate = " + cb_BaudRate_Plc.Text);
            if (!String.IsNullOrWhiteSpace(txt_StationId.Text) && cb_COMPort_Plc.SelectedIndex != -1 && cb_BaudRate_Plc.SelectedIndex != -1 )
            {
                //MessageBox.Show("Input Sensors = " + inputSensorsArray.Length + "Process Status = " + processStatusArray.Length + "Pgm Selection = " + programSelectionArray.Length);
                if (inputSensorsArray.Length > 0 && processStatusArray.Length > 0 && programSelectionArray.Length > 0)
                {
                    Int32.TryParse(txt_StationId.Text, out slaveAddress);
                    //MessageBox.Show("Station Address = " + slaveAddress);
                    ReadCoils(processStatusArray);
                    //ReadCoils(programSelectionArray);
                    //ReadInputs(inputSensorsArray);
                }
                else
                {
                    MessageBox.Show("Input Sensor, Process Status and Program Selection addresses are mandatory...!!");
                }
            }
            else
            {
                MessageBox.Show("Station ID, COM Port and Baudrate are mandatory...!!");
            }
        }
    }
}
