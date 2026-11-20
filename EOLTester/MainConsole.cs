using MS.WindowsAPICodePack.Internal;
using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Configuration;
using System.Data;
using System.Data.OleDb;
using System.Drawing;
using System.IO;
using System.IO.Ports;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class MainConsole : Form
    {
        private string machineID = string.Empty;
        private string archiveFolder1 = string.Empty;
        private string archiveFolder2 = string.Empty;

        public MainConsole()
        {
            InitializeComponent();
        }

        private void MainConsole_Load(object sender, EventArgs e)
        {
            int noOfDays = 0;
            using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText = "SELECT DateDiff('d', MAX(TEST_DAY_DATE), Date()) AS DIFFINDAYS FROM TBL_PART_RUNNING_SERIAL";
                dbCon.Open();
                var reader = cmd.ExecuteReader();
                while (reader.Read())
                {
                    noOfDays = Convert.IsDBNull(reader["DIFFINDAYS"]) ? 0 : Convert.ToInt32(reader["DIFFINDAYS"]);
                    break;
                }
            }

            if (noOfDays < 0)
            {
                MessageBox.Show("The SYSTEM Date is incorrect. Please consult Line Supervisor and Line Quality Incharge. The Application will close now.");
                this.Close();
            }
            else if (noOfDays > 2)
            {
                MessageBox.Show("The Last Test Date is more than 2 days older. Please consult Line Supervisor and Line Quality Incharge before you proceed with the Testing.");
            }

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["MACHINE_ID"] != null && settings["ARCHIVE_FOLDER_1"] != null && Directory.Exists(settings["ARCHIVE_FOLDER_1"].Value) 
                && settings["ARCHIVE_FOLDER_2"] != null && Directory.Exists(settings["ARCHIVE_FOLDER_2"].Value))
            {
                machineID = settings["MACHINE_ID"].Value;
                archiveFolder1 = settings["ARCHIVE_FOLDER_1"].Value;
                archiveFolder2 = settings["ARCHIVE_FOLDER_2"].Value;

                toolStripBtn_COMPortSettings.Enabled = true;
                toolStripBtn_Settings.Enabled = true;
                toolStripBtn_Test.Enabled = true;
                toolStripBtn_WorkData.Enabled = true;

//                MessageBox.Show("Older Data will start archiving now...");
                archiveOldData();
            }
            else
            {
                toolStripBtn_COMPortSettings.Enabled = false;
                toolStripBtn_Settings.Enabled = false;
                toolStripBtn_Test.Enabled = false;
                toolStripBtn_WorkData.Enabled = false;
            }
        }

        private async void archiveOldData()
        {
            await Task.Delay(10);

            int count = 0;
            using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
            {
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT COUNT(*) AS CNT FROM TBL_TEST_DATA WHERE DateDiff('d', Date(), TD_DATETIME) > 120", dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);

                foreach (DataRow row in dataTable.Rows)
                {
                    count = row.Field<int>("CNT");
                    break;
                }
            }

            if (count > 0)
            {
                MessageBox.Show("There are "+count+" records that are older than 120 days.");

                using (OleDbConnection dbCon = new OleDbConnection(Common.Constants.dbConnectionString))
                {
                    dbCon.Open();
                    OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT * FROM TBL_TEST_DATA WHERE DateDiff('d', Date(), TD_DATETIME) > 90", dbCon);
                    DataTable dataTable = new DataTable();
                    adapter.Fill(dataTable);

                    ExportToExcel(dataTable);
                }
            }
//            else
//                MessageBox.Show("There are no records that are older than 120 days.");
        }

        private void ExportToExcel(DataTable dt)
        {
            string fileName = machineID + "_Archive_" + DateTime.Now.ToString("MMddyyyy_hhmmsstt") + ".csv";
            string completeFIlePath1 = Path.Combine(archiveFolder1, fileName);
            string completeFIlePath2 = Path.Combine(archiveFolder2, fileName);

            var streamWriters = new List<StreamWriter>();
            streamWriters.Add(new StreamWriter(completeFIlePath1));
            streamWriters.Add(new StreamWriter(completeFIlePath2));

            Parallel.ForEach(streamWriters, sw => {
                for (int i = 0; i < dt.Columns.Count; i++) 
                    sw.Write(dt.Columns[i].ToString().ToUpper() + ",");
                sw.WriteLine();

                for (int i = 0; i < (dt.Rows.Count); i++)
                {
                    for (int j = 0; j < dt.Columns.Count; j++)
                        if (dt.Rows[i][j] != null) sw.Write(Convert.ToString(dt.Rows[i][j]) + ",");
                        else sw.Write(",");
                    sw.WriteLine();
                }
                sw.Dispose();
            });
        }

        private void toolStripBtn_COMPortSettings_Click(object sender, EventArgs e)
        {
            this.Hide();
            COMPortSettings settings = new COMPortSettings();
            settings.ShowDialog();
            this.Show();
        }

        private void toolStripBtn_Settings_Click(object sender, EventArgs e)
        {
            this.Hide();
            ModelSettings settings = new ModelSettings();
            settings.ShowDialog();
            this.Show();
        }

        private void toolStripBtn_Test_Click(object sender, EventArgs e)
        {
            this.Hide();
            TestConsole testConsole = new TestConsole();
            testConsole.ShowDialog();
            this.Show();
        }

        private void toolStripBtn_WorkData_Click(object sender, EventArgs e)
        {
            this.Hide();
            DataConsole dataConsole = new DataConsole();
            dataConsole.ShowDialog();
            this.Show();
        }

        private void toolStripBtn_Admin_Click(object sender, EventArgs e)
        {
            this.Hide();
            AdminConsole admin = new AdminConsole();
            admin.ShowDialog();
        }

        private void userManualToolStripMenuItem_Click(object sender, EventArgs e)
        {
            MessageBox.Show("User Manual coming soon...");
        }

        private void supportToolStripMenuItem_Click(object sender, EventArgs e)
        {
            SupportInfo supportInfo = new SupportInfo();
            supportInfo.Show();
        }

        private void toolStripBtn_Exit_Click(object sender, EventArgs e)
        {
            this.Close();
        }

        private void MainConsole_FormClosed(object sender, FormClosedEventArgs e)
        {
            //exit application when form is closed
            Application.Exit();
        }

        private void toolStripButton_LotLabels_Click(object sender, EventArgs e)
        {
            this.Hide();
            LotLabelConsole lotLabelConsole = new LotLabelConsole();
            lotLabelConsole.ShowDialog();
            this.Show();
        }
    }
}
