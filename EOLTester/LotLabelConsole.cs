using System;
using System.Configuration;
using System.Data;
using System.Data.OleDb;
using System.IO;
using System.Linq;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class LotLabelConsole : Form
    {
        private LotLabelPrinter _lotPrinter;

        public LotLabelConsole()
        {
            InitializeComponent();
            statusStrip1.Padding = new Padding(statusStrip1.Padding.Left, statusStrip1.Padding.Top, statusStrip1.Padding.Left, statusStrip1.Padding.Bottom);
        }

        private void LotLabelConsole_Load(object sender, EventArgs e)
        {
            dateTimePicker_Date.Value = DateTime.Today;

            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["MACHINE_ID"] != null) lbl_MacID.Text = settings["MACHINE_ID"].Value;

            // Initial load for today's date
            LoadPartsForDate(dateTimePicker_Date.Value.Date);

            // Load All Part Numbers For Settings
            LoadLotLabelPrnFiles();
            LoadAllParts();

            string prnBasePath = AppDomain.CurrentDomain.BaseDirectory; // or a specific "PrnFiles" folder
            _lotPrinter = new LotLabelPrinter(Common.Constants.lotPrinterName, prnBasePath);
        }

        private void LoadLotLabelPrnFiles()
        {
            string filePath = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "LotLabelPrintFileNames.txt");

            cb_PrnFileList.Items.Clear();
            cb_PrnFileList.Items.Add("Select PRN File");   // placeholder

            // --- File missing ---
            if (!File.Exists(filePath))
            {
                MessageBox.Show(
                    "LotLabelPrintFileNames.txt not found in the application directory.",
                    "File Missing",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );

                cb_PrnFileList.SelectedIndex = 0;
                return;
            }

            string raw = File.ReadAllText(filePath);

            // --- File empty or only whitespace ---
            if (string.IsNullOrWhiteSpace(raw))
            {
                MessageBox.Show(
                    "LotLabelPrintFileNames.txt is empty. No PRN files were loaded.",
                    "Empty File",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );

                cb_PrnFileList.SelectedIndex = 0;
                return;
            }

            // --- Parse entries ---
            var names = raw
                .Split(new[] { ',', '\r', '\n' }, StringSplitOptions.RemoveEmptyEntries)
                .Select(s => s.Trim())
                .Where(s => s.Length > 0)
                .ToList();   // materialize so we can test Count

            // --- Case: file had commas but no valid names ---
            if (names.Count == 0)
            {
                MessageBox.Show(
                    "LotLabelPrintFileNames.txt does not contain any valid PRN file names.\n" +
                    "Please update the file.",
                    "Invalid Content",
                    MessageBoxButtons.OK,
                    MessageBoxIcon.Warning
                );

                cb_PrnFileList.SelectedIndex = 0;
                return;
            }

            // --- Load valid names ---
            foreach (var name in names)
                cb_PrnFileList.Items.Add(name);

            cb_PrnFileList.SelectedIndex = 0;
        }

        private void LoadAllParts()
        {
            cb_All_Parts.Items.Clear();
            cb_All_Parts.Items.Add("Select Part Number");

            using (var conn = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = conn.CreateCommand())
            {
                cmd.CommandText = @"
                    SELECT DISTINCT MM_PART_NUMBER
                    FROM TBL_MODEL_MASTER
                    WHERE MM_STATUS = ?
                    ORDER BY MM_PART_NUMBER
                ";

                cmd.Parameters.AddWithValue("?", true);

                conn.Open();
                using (var reader = cmd.ExecuteReader())
                {
                    while (reader.Read())
                    {
                        cb_All_Parts.Items.Add(reader["MM_PART_NUMBER"].ToString());
                    }
                }
            }

            cb_All_Parts.SelectedIndex = 0;   // placeholder visible
        }

        private void LoadPartsForDate(DateTime selectedDate)
        {
            cb_PartNumber.Items.Clear();
            cb_PartNumber.Items.Add("Select Part Number");

            string sql = @"SELECT DISTINCT PART_NUMBER FROM TBL_PRODUCTION_LOT_LABELS WHERE WORK_DATE = ? ORDER BY PART_NUMBER";

            using (var conn = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = new OleDbCommand(sql, conn))
            {
                cmd.Parameters.AddWithValue("?", selectedDate);

                conn.Open();
                using (var reader = cmd.ExecuteReader())
                {
                    while (reader.Read())
                    {
                        cb_PartNumber.Items.Add(reader["PART_NUMBER"].ToString());
                    }
                }
            }

            cb_PartNumber.SelectedIndex = 0;   // placeholder visible
        }

        private void ClearGrid()
        {
            dgv_LotLabels.DataSource = null;
        }

        private void dateTimePicker_Date_ValueChanged(object sender, EventArgs e)
        {
            LoadPartsForDate(dateTimePicker_Date.Value.Date);
            ClearGrid();
        }

        private void cb_PartNumber_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (cb_PartNumber.SelectedIndex <= 0) // "Select Part Number"
            {
                ClearGrid();
                return;
            }

            string partNumber = cb_PartNumber.SelectedItem.ToString();
            DateTime workDate = dateTimePicker_Date.Value.Date;

            LoadGridForPart(partNumber, workDate);
        }

        private void LoadGridForPart(string partNumber, DateTime workDate)
        {
            var dt = new DataTable();

            string sql = @"
                SELECT 
                    PART_NUMBER,
                    MODEL_NAME,
                    WORK_DATE,
                    LOT_LABEL_NUMBER,
                    LOT_LABEL_SERIAL,
                    LOT_SIZE,
                    STARTING_TRACEABILITY_CODE,
                    ENDING_TRACEABILITY_CODE,
                    IS_PRINTED,
                    LABEL_PRINT_TIME,
                    EMPLOYEE_CODE
                FROM TBL_PRODUCTION_LOT_LABELS
                WHERE WORK_DATE = ? AND PART_NUMBER = ?
                ORDER BY LOT_LABEL_NUMBER";

            using (var conn = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = new OleDbCommand(sql, conn))
            using (var da = new OleDbDataAdapter(cmd))
            {
                // ensure parameter types and order match the ? placeholders
                cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = workDate.Date });
                cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = partNumber });

                da.Fill(dt);
            }
        
            // bind result to grid (assumes you've defined columns in the designer and AutoGenerateColumns = false)
            dgv_LotLabels.AutoGenerateColumns = false;
            dgv_LotLabels.DataSource = dt;
            dgv_LotLabels.ClearSelection();
            btn_Print.Enabled = false;
        }

        private void cb_All_Parts_SelectedIndexChanged(object sender, EventArgs e)
        {
            // Temporarily detach to avoid re-entry while we update other controls
            cb_All_Parts.SelectedIndexChanged -= cb_All_Parts_SelectedIndexChanged;
            try
            {
                // If user selected the placeholder (index 0) -> reset PRN and lot size
                if (cb_All_Parts.SelectedIndex == 0)
                {
                    cb_PrnFileList.SelectedIndex = 0;           // "Select PRN File"
                    txt_LotSize.Text = string.Empty;            // clear lot size
                    return;
                }

                // Normal path: apply settings for chosen part
                var partNumber = cb_All_Parts.SelectedItem?.ToString();
                if (!string.IsNullOrWhiteSpace(partNumber))
                    ApplySettingsForPart(partNumber);
            }
            finally
            {
                // Re-attach handler
                cb_All_Parts.SelectedIndexChanged += cb_All_Parts_SelectedIndexChanged;
            }
        }

        private void ApplySettingsForPart(string partNumber)
        {
            string prnFileName = null;
            int lotSize = 0;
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
                                prnFileName = rdr["PRN_FILE_NAME"].ToString().Trim();

                            if (rdr["LOT_SIZE"] != DBNull.Value)
                                int.TryParse(rdr["LOT_SIZE"].ToString(), out lotSize);
                        }
                    }
                }
            }
            catch (Exception ex)
            {
                // Fail safe: show error and keep UI consistent
                MessageBox.Show("Error reading settings: " + ex.Message, "Database Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
                cb_PrnFileList.SelectedIndex = 0;
                txt_LotSize.Text = string.Empty;
                return;
            }

            if (!settingsFound)
            {
                // No settings row -> defaults
                cb_PrnFileList.SelectedIndex = 0;
                txt_LotSize.Text = string.Empty;
                return;
            }

            // If settings exist, assume PRN and LotSize are valid.
            // Select PRN in combo only if it already exists in the control; otherwise pick placeholder.
            if (!string.IsNullOrEmpty(prnFileName))
            {
                int idx = cb_PrnFileList.FindStringExact(prnFileName);
                cb_PrnFileList.SelectedIndex = (idx >= 0) ? idx : 0;
            }
            else
            {
                cb_PrnFileList.SelectedIndex = 0;
            }

            // Fill lot size (show as empty if zero)
            txt_LotSize.Text = (lotSize > 0) ? lotSize.ToString() : string.Empty;
        }

        private void btn_Save_Click(object sender, EventArgs e)
        {
            // Basic validation
            if (cb_All_Parts.SelectedItem == null)
            {
                MessageBox.Show("Select a Part Number first.");
                return;
            }
            var part = cb_All_Parts.SelectedItem.ToString();

            // PRN must be a real choice (index 0 = "Select PRN File")
            if (cb_PrnFileList.SelectedIndex <= 0)
            {
                MessageBox.Show("Please select a PRN file from the list.");
                return;
            }
            var prnFile = cb_PrnFileList.SelectedItem.ToString();

            if (!int.TryParse(txt_LotSize.Text?.Trim(), out int lotSize) || lotSize <= 0)
            {
                MessageBox.Show("Enter a valid Lot Size (positive integer).");
                return;
            }

            try
            {
                UpsertLotLabelSettings(part, prnFile, lotSize);
                MessageBox.Show("Settings saved.", "Success", MessageBoxButtons.OK, MessageBoxIcon.Information);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Failed to save settings: " + ex.Message, "Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private void UpsertLotLabelSettings(string partNumber, string prnFileName, int lotSize)
        {
            using (var conn = new OleDbConnection(Common.Constants.dbConnectionString))
            using (var cmd = conn.CreateCommand())
            {
                conn.Open();

                // Check existence
                cmd.CommandText = "SELECT COUNT(*) FROM TBL_LOT_LABEL_SETTINGS WHERE PART_NUMBER = ?";
                cmd.Parameters.AddWithValue("?", partNumber);
                int exists = Convert.ToInt32(cmd.ExecuteScalar());

                cmd.Parameters.Clear();

                if (exists == 0)
                {
                    cmd.CommandText = @"INSERT INTO TBL_LOT_LABEL_SETTINGS (PART_NUMBER, PRN_FILE_NAME, LOT_SIZE) VALUES (?, ?, ?)";
                    cmd.Parameters.AddWithValue("?", partNumber);
                    cmd.Parameters.AddWithValue("?", prnFileName);
                    cmd.Parameters.AddWithValue("?", lotSize);
                    cmd.ExecuteNonQuery();
                }
                else
                {
                    cmd.CommandText = @"UPDATE TBL_LOT_LABEL_SETTINGS SET PRN_FILE_NAME = ?, LOT_SIZE = ? WHERE PART_NUMBER = ?";
                    cmd.Parameters.AddWithValue("?", prnFileName);
                    cmd.Parameters.AddWithValue("?", lotSize);
                    cmd.Parameters.AddWithValue("?", partNumber);
                    cmd.ExecuteNonQuery();
                }
            }
        }

        private LotLabelRecord BuildRecordFromSelectedRow()
        {
            var row = dgv_LotLabels.CurrentRow;
            if (row == null) return null;

            return new LotLabelRecord
            {
                PartNumber = Convert.ToString(row.Cells["PART_NUMBER"].Value),
                WorkDate = Convert.ToDateTime(row.Cells["WORK_DATE"].Value),
                LotLabelNumber = Convert.ToInt32(row.Cells["LOT_LABEL_NUMBER"].Value),
                LotLabelSerial = Convert.ToString(row.Cells["LOT_LABEL_SERIAL"].Value),
                LotSize = Convert.ToInt32(row.Cells["LOT_SIZE"].Value),
                StartTraceCode = Convert.ToString(row.Cells["STARTING_TRACEABILITY_CODE"].Value),
                EndTraceCode = Convert.ToString(row.Cells["ENDING_TRACEABILITY_CODE"].Value),
                EmployeeCode = Convert.ToString(row.Cells["EMPLOYEE_CODE"].Value),
                // Use stored original print time (string) as-is
                LabelPrintTime = Convert.ToString(row.Cells["LABEL_PRINT_TIME"].Value),
                IsPrinted = Convert.ToBoolean(row.Cells["IS_PRINTED"].Value),
                ModelName = Convert.ToString(row.Cells["MODEL_NAME"].Value),
            };
        }

        private string GetPrnFileNameForPart(string partNumber)
        {
            const string sql = @"
                        SELECT PRN_FILE_NAME
                        FROM TBL_LOT_LABEL_SETTINGS
                        WHERE PART_NUMBER = ?";

            using var conn = new OleDbConnection(Common.Constants.dbConnectionString);
            using var cmd = new OleDbCommand(sql, conn);
            cmd.Parameters.AddWithValue("?", partNumber);
            conn.Open();
            object result = cmd.ExecuteScalar();
            return result == null || result == DBNull.Value
                ? null
                : Convert.ToString(result);
        }

        private void btn_Print_Click(object sender, EventArgs e)
        {
            if (dgv_LotLabels.CurrentRow == null)
            {
                MessageBox.Show("Please select a lot label to print.");
                return;
            }

            var rec = BuildRecordFromSelectedRow();
            if (rec == null)
            {
                MessageBox.Show("Invalid selection.");
                return;
            }

            string prnFileName = GetPrnFileNameForPart(rec.PartNumber);
            if (string.IsNullOrWhiteSpace(prnFileName))
            {
                MessageBox.Show("No PRN file configured for this part. Cannot print.");
                return;
            }

            try
            {
                _lotPrinter.Print(rec, prnFileName);
            }
            catch (Exception ex)
            {
                MessageBox.Show("Error while printing lot label:\n" + ex.Message);
            }
        }

        private void dgv_LotLabels_SelectionChanged(object sender, EventArgs e)
        {
            btn_Print.Enabled = dgv_LotLabels.CurrentRow != null;
        }
    }
}
