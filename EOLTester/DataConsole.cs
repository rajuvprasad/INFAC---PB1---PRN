using System;
using System.Collections.Generic;
using System.Configuration;
using System.Data;
using System.Data.OleDb;
using System.Drawing;
using System.IO;
using System.Text;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class DataConsole : Form
    {
        private DataTable dataTable;

        private DateTime? _oldestRecordDate = null;
        private DateTime _archiveCutoffDate;
        private int _archiveRecordCount;

        public DataConsole()
        {
            InitializeComponent();
            statusStrip1.Padding = new Padding(statusStrip1.Padding.Left, statusStrip1.Padding.Top, statusStrip1.Padding.Left, statusStrip1.Padding.Bottom);
        }

        private void DataConsole_Load(object sender, EventArgs e)
        {
            var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
            var settings = configSettings.AppSettings.Settings;

            if (settings["MACHINE_ID"] != null)
            {
                lbl_MacID.Text = settings["MACHINE_ID"].Value;
            }

            Fill_PartNumber_Combo();

            // Existing date filters
            dateTimePicker_StartDate.MaxDate = DateTime.Today;
            dateTimePicker_EndDate.MaxDate = DateTime.Today;
            dateTimePicker_StartDate.Value = DateTime.Today;
            dateTimePicker_EndDate.Value = DateTime.Today;

            cb_Result.SelectedIndex = 0;
            cb_PartStatus.SelectedIndex = 0;

            // Initial data load (full DB, as per your design)
            get_Data();

            // Archive section initialization (triggers LoadArchiveSummary via event)
            cmbRetentionDays.SelectedIndex = 0;
        }

        private string getDateFilter()
        {
            DateTime startDate = dateTimePicker_StartDate.Value.Date;
            DateTime endDateExclusive = dateTimePicker_EndDate.Value.Date.AddDays(1);

            return "TD_RECORD_DATE >= #" + startDate.ToString("MM/dd/yyyy") + "# " +
                   "AND TD_RECORD_DATE < #" + endDateExclusive.ToString("MM/dd/yyyy") + "#";
        }

        private void Fill_PartNumber_Combo()
        {
            try
            {
                using OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString);
                dbCon.Open();

                using (OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT DISTINCT MM_PART_NUMBER FROM TBL_MODEL_MASTER ORDER BY MM_PART_NUMBER", dbCon))
                {
                    DataTable cb_DataTable = new DataTable();
                    adapter.Fill(cb_DataTable);

                    // Insert ALL option at top
                    DataRow row = cb_DataTable.NewRow();
                    row["MM_PART_NUMBER"] = "ALL";
                    cb_DataTable.Rows.InsertAt(row, 0);

                    cb_PartNumber.DataSource = cb_DataTable;
                    cb_PartNumber.DisplayMember = "MM_PART_NUMBER";
                    cb_PartNumber.ValueMember = "MM_PART_NUMBER";
                    cb_PartNumber.SelectedIndex = 0;
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show("Failed to load part numbers: " + ex.Message);
            }
        }

        private void get_Data()
        {
            dgv_Report.DataSource = null;
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                dbCon.Open();
                string selectCmdTxt = " SELECT * FROM TBL_MODEL_MASTER, TBL_TEST_DATA WHERE MM_PART_NUMBER = TD_PART_NUMBER ORDER BY MM_PART_NUMBER, TD_RECORD_DATE ";
                OleDbDataAdapter adapter = new OleDbDataAdapter(selectCmdTxt, dbCon);
                dataTable = new DataTable();
                adapter.Fill(dataTable);
                if (dataTable.Rows.Count > 0)
                {
                    dataTable.DefaultView.RowFilter = getDateFilter();

                    dgv_Report.AutoGenerateColumns = false;
                    dgv_Report.DataSource = dataTable;
                    dgv_Report.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
                    dgv_Report.ClearSelection();
                }
            }
            populate_SerialNumberColumn();
        }

        private void populate_SerialNumberColumn()
        {
            int i = 1;
            foreach (DataGridViewRow row in dgv_Report.Rows)
                row.Cells["SlNo"].Value = i++;
        }

        private void dateTimePicker_StartDate_ValueChanged(object sender, EventArgs e)
        {
            DateTime startDate = dateTimePicker_StartDate.Value.Date;

            // Restrict EndDate selection
            dateTimePicker_EndDate.MinDate = startDate;

            // Fix existing invalid EndDate
            if (dateTimePicker_EndDate.Value.Date < startDate)
            {
                dateTimePicker_EndDate.Value = startDate;
            }
        }

        private void dateTimePicker_EndDate_ValueChanged(object sender, EventArgs e)
        {
            DateTime endDate = dateTimePicker_EndDate.Value.Date;

            dateTimePicker_StartDate.MaxDate = endDate;

            if (dateTimePicker_StartDate.Value.Date > endDate)
            {
                dateTimePicker_StartDate.Value = endDate;
            }
        }

        private string getSelectedValue(ComboBox comboBox, string columnName)
        {
            DataRowView dataRowView = comboBox.SelectedItem as DataRowView;
            string value = string.Empty;

            if (dataRowView != null)
                value = dataRowView.Row[columnName] as string;

            return value;
        }

        private void btn_Search_Click(object sender, EventArgs e)
        {
            dgv_Report.DataSource = null;
            dataTable.DefaultView.RowFilter = String.Empty;
            string searchCriteria = String.Empty;

            searchCriteria = getDateFilter();

            if (!getSelectedValue(cb_PartNumber, "MM_PART_NUMBER").Equals("ALL"))
            {
                searchCriteria += " AND MM_PART_NUMBER = '" + getSelectedValue(cb_PartNumber, "MM_PART_NUMBER") + "'";
            }

            if (!cb_Result.SelectedItem.ToString().Equals("ALL"))
            {
                searchCriteria += " AND TD_OVERALL_STATUS = '" + cb_Result.SelectedItem.ToString() + "'";
            }

            if (getSelectedValue(cb_PartNumber, "MM_PART_NUMBER").Equals("ALL") && !cb_PartStatus.SelectedItem.ToString().Equals("ALL"))
            {
                if (cb_PartStatus.SelectedItem.ToString().Equals("ACTIVE"))
                    searchCriteria += " AND MM_STATUS = " + true;
                else
                    searchCriteria += " AND MM_STATUS = " + false;
            }
            dataTable.DefaultView.RowFilter = searchCriteria;
            dgv_Report.AutoGenerateColumns = false;
            dgv_Report.DataSource = dataTable;
            dgv_Report.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
            dgv_Report.ClearSelection();
            populate_SerialNumberColumn();
        }

        private void cb_PartNumber_SelectedIndexChanged(object sender, EventArgs e)
        {
            if (!getSelectedValue(cb_PartNumber, "MM_PART_NUMBER").Equals("ALL"))
            {
                bool isActive = false;
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " SELECT MM_STATUS FROM TBL_MODEL_MASTER WHERE MM_PART_NUMBER = @partNumber ";
                    cmd.Parameters.AddWithValue("partNumber", getSelectedValue(cb_PartNumber, "MM_PART_NUMBER"));
                    dbCon.Open();
                    OleDbDataReader reader = cmd.ExecuteReader();
                    while (reader.Read())
                    {
                        isActive = reader.GetBoolean(0);
                    }
                }
                cb_PartStatus.SelectedIndex = isActive ? cb_PartStatus.FindString("ACTIVE") : cb_PartStatus.FindString("INACTIVE");
                cb_PartStatus.Enabled = false;
            }
            else
            {
                cb_PartStatus.Enabled = true;
            }
        }

        private void btn_ExportToExcel_Click(object sender, EventArgs e)
        {
            DataTable dt = BuildDataTableFromGrid(dgv_Report);
            ExportToCsv(dt); // UI wrapper
        }

        private DataTable BuildDataTableFromGrid(DataGridView dgv)
        {
            DataTable dt = new DataTable();

            foreach (DataGridViewColumn col in dgv.Columns)
            {
                dt.Columns.Add(col.HeaderText);
            }

            foreach (DataGridViewRow row in dgv.Rows)
            {
                if (row.IsNewRow) continue;

                DataRow dRow = dt.NewRow();

                foreach (DataGridViewCell cell in row.Cells)
                {
                    dRow[cell.ColumnIndex] = cell.Value ?? DBNull.Value;
                }

                dt.Rows.Add(dRow);
            }

            return dt;
        }

        private bool WriteCsvToFile(string filePath, DataTable dt)
        {
            var textColumns = new HashSet<string>
            {
                "TD_LOT_NUMBER",
                "MM_PART_NUMBER"
            };

            try
            {
                using (var fs = new FileStream(filePath, FileMode.Create, FileAccess.Write))
                using (var wr = new StreamWriter(fs, new UTF8Encoding(true)))
                {
                    // Header
                    for (int i = 0; i < dt.Columns.Count; i++)
                    {
                        wr.Write(EscapeCsv(dt.Columns[i].ColumnName));
                        if (i < dt.Columns.Count - 1)
                            wr.Write(",");
                    }
                    wr.WriteLine();

                    // Rows
                    foreach (DataRow row in dt.Rows)
                    {
                        for (int i = 0; i < dt.Columns.Count; i++)
                        {
                            string columnName = dt.Columns[i].ColumnName;
                            string value = row[i]?.ToString() ?? string.Empty;

                            // Force Excel to treat as text
                            if (textColumns.Contains(columnName) && !string.IsNullOrEmpty(value))
                            {
                                value = $"=\"{value}\"";
                            }

                            wr.Write(EscapeCsv(value));

                            if (i < dt.Columns.Count - 1)
                                wr.Write(",");
                        }
                        wr.WriteLine();
                    }
                }

                return true;
            }
            catch
            {
                return false;
            }
        }

        private bool ExportToCsv(DataTable dt)
        {
            if (dt == null || dt.Rows.Count == 0)
            {
                MessageBox.Show("No data to export.");
                return false;
            }

            using (SaveFileDialog sfd = new SaveFileDialog())
            {
                sfd.Filter = "CSV file (*.csv)|*.csv";
                sfd.FileName = "Report_" + DateTime.Now.ToString("yyyyMMdd_HHmmss") + ".csv";

                if (sfd.ShowDialog() != DialogResult.OK)
                    return false;

                bool success = WriteCsvToFile(sfd.FileName, dt);

                if (success)
                {
                    MessageBox.Show("Report successfully exported.");
                }
                else
                {
                    MessageBox.Show("Export failed. Please try again.");
                }

                return success;
            }
        }

        private string EscapeCsv(string value)
        {
            if (value.Contains(",") || value.Contains("\"") || value.Contains("\n"))
            {
                value = value.Replace("\"", "\"\"");
                return $"\"{value}\"";
            }
            return value;
        }

        private void cmbRetentionDays_SelectedIndexChanged(object sender, EventArgs e)
        {
            LoadArchiveSummary();
        }

        private void LoadArchiveSummary()
        {
            int retentionDays = Convert.ToInt32(cmbRetentionDays.SelectedItem);

            _archiveCutoffDate = DateTime.Today.AddDays(-retentionDays);

            int totalRecords = 0;
            _oldestRecordDate = null;
            _archiveRecordCount = 0;

            using (OleDbConnection con = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                con.Open();

                // 1. Total records (do this FIRST)
                using (OleDbCommand cmd = new OleDbCommand(
                    "SELECT COUNT(*) FROM TBL_TEST_DATA", con))
                {
                    totalRecords = Convert.ToInt32(cmd.ExecuteScalar());
                }

                if (totalRecords > 0)
                {
                    // 2. Oldest record date
                    using (OleDbCommand cmd = new OleDbCommand(
                        "SELECT MIN(TD_RECORD_DATE) FROM TBL_TEST_DATA", con))
                    {
                        object result = cmd.ExecuteScalar();
                        if (result != DBNull.Value)
                        {
                            _oldestRecordDate = Convert.ToDateTime(result);
                        }
                    }

                    // 3. Records eligible for archive (ONLY cutoff logic)
                    using (OleDbCommand cmd = new OleDbCommand(
                        "SELECT COUNT(*) FROM TBL_TEST_DATA WHERE TD_RECORD_DATE < @CutoffDate", con))
                    {
                        cmd.Parameters.AddWithValue("@CutoffDate", _archiveCutoffDate.AddDays(1));
                        _archiveRecordCount = Convert.ToInt32(cmd.ExecuteScalar());
                    }
                }
            }

            // Oldest Record Date
            lblOldestRecordDate.Text = _oldestRecordDate?.ToString("yyyy-MM-dd") ?? "--";

            // Archive Cutoff Date
            lblCutoffDate.Text = _archiveCutoffDate.ToString("yyyy-MM-dd");

            // Counts
            lblTotalRecords.Text = totalRecords.ToString("N0");
            lblArchiveRecords.Text = _archiveRecordCount.ToString("N0");
        }

        private void btnArchive_Click(object sender, EventArgs e)
        {
            // Step 0: Validation
            if (_archiveRecordCount == 0 || !_oldestRecordDate.HasValue)
            {
                MessageBox.Show("No records available for archiving.");
                return;
            }

            string oldestRecordDateText = _oldestRecordDate?.ToString("yyyyMMdd") ?? "--";

            // Step 1: Confirmation
            DialogResult result = MessageBox.Show(
                $"You are about to archive {_archiveRecordCount:N0} records.\n\n" +
                $"Date Range: {oldestRecordDateText} to {_archiveCutoffDate:yyyyMMdd}\n\n" +
                "This action will permanently remove data from the database immediately after successful archiving.\n\n" +
                "Do you want to continue?",
                "Confirm Data Archive",
                MessageBoxButtons.YesNo,
                MessageBoxIcon.Warning
            );

            if (result != DialogResult.Yes)
                return;

            // -------- Step 2: Fetch Archive Data --------
            try
            {
                // Lock UI
                btnArchive.Enabled = false;
                cmbRetentionDays.Enabled = false;
                btn_Search.Enabled = false;
                btn_ExportToExcel.Enabled = false;

                // Fetch archive data from DB
                using (OleDbConnection con = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                {
                    con.Open();

                    string query = @"
                        SELECT *
                        FROM TBL_MODEL_MASTER, TBL_TEST_DATA
                        WHERE MM_PART_NUMBER = TD_PART_NUMBER
                        AND TD_RECORD_DATE < @CutoffDate
                        ORDER BY MM_PART_NUMBER, TD_RECORD_DATE";

                    using (OleDbCommand cmd = new OleDbCommand(query, con))
                    {
                        cmd.Parameters.AddWithValue("@CutoffDate", _archiveCutoffDate.AddDays(1));

                        OleDbDataAdapter adapter = new OleDbDataAdapter(cmd);
                        DataTable archiveTable = new DataTable();
                        adapter.Fill(archiveTable);

                        // Bind to grid
                        dgv_Report.DataSource = null;
                        dgv_Report.AutoGenerateColumns = false;
                        dgv_Report.DataSource = archiveTable;

                        dgv_Report.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
                        dgv_Report.ClearSelection();

                        populate_SerialNumberColumn();
                    }
                }

                // -------- Step 3: Export to CSV --------

                // Build DataTable from grid
                DataTable archiveData = BuildDataTableFromGrid(dgv_Report);

                // Generate file name
                DateTime now = DateTime.Now;

                string fileName = $"Archived_Data_{oldestRecordDateText}_{_archiveCutoffDate:yyyyMMdd}_{now:yyyyMMdd_HHmmss}.csv";

                // Base directory (you decide location)
                string baseDirectory = Environment.GetFolderPath(Environment.SpecialFolder.Desktop);
                //string baseDirectory = AppDomain.CurrentDomain.BaseDirectory;
                string archiveFolder = Path.Combine(baseDirectory, "Archive Data");

                if (!Directory.Exists(archiveFolder))
                {
                    Directory.CreateDirectory(archiveFolder);
                }

                // Full path
                string fullPath = Path.Combine(archiveFolder, fileName);

                // Write file
                bool fileSuccess = WriteCsvToFile(fullPath, archiveData);

                // -------- Step 4: File result handling --------

                if (!fileSuccess)
                {
                    // File write failed → ensure no partial file remains
                    if (File.Exists(fullPath))
                    {
                        try { File.Delete(fullPath); } catch { }
                    }

                    MessageBox.Show(
                        "Archive failed.\n\n" +
                        "The system was unable to create the archive file.\n" +
                        "No data has been deleted from the database.\n\n" +
                        "Please try again later.",
                        "Archive Failed",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Error
                    );

                    return;
                }

                // File success → proceed with DB delete
                bool dbDeleteSuccess = false;

                using (OleDbConnection con = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                {
                    con.Open();

                    using (OleDbTransaction txn = con.BeginTransaction())
                    {
                        try
                        {
                            string deleteQuery = @"
                                DELETE FROM TBL_TEST_DATA
                                WHERE TD_RECORD_DATE < @CutoffDate";

                            using (OleDbCommand cmd = new OleDbCommand(deleteQuery, con, txn))
                            {
                                cmd.Parameters.AddWithValue("@CutoffDate", _archiveCutoffDate.AddDays(1));
                                cmd.ExecuteNonQuery();
                            }

                            txn.Commit();
                            dbDeleteSuccess = true;
                        }
                        catch
                        {
                            txn.Rollback();
                            dbDeleteSuccess = false;
                        }
                    }
                }

                // Final Outcome Handling
                if (dbDeleteSuccess)
                {
                    MessageBox.Show(
                        "Archive completed successfully.\n\n" +
                        $"File: {Path.GetFileName(fullPath)}\n" +
                        $"Location: {archiveFolder}\n" +
                        $"Date Range: {oldestRecordDateText} to {_archiveCutoffDate:yyyy-MM-dd}\n" +
                        $"Records Archived: {_archiveRecordCount:N0}\n\n" +
                        "The data has been successfully removed from the database.",
                        "Archive Success",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Information
                    );

                    LoadArchiveSummary();
                    dgv_Report.DataSource = null;
                }
                else
                {
                    MessageBox.Show(
                        "Archive file created successfully.\n\n" +
                        $"File: {Path.GetFileName(fullPath)}\n" +
                        $"Location: {archiveFolder}\n" +
                        $"Date Range: {oldestRecordDateText} to {_archiveCutoffDate:yyyy-MM-dd}\n" +
                        $"Records Archived: {_archiveRecordCount:N0}\n\n" +
                        "However, deletion of archived data from the database failed.\n" +
                        "The data still exists in the system.\n\n" +
                        "Please delete the archived data manually from the database.",
                        "Partial Success",
                        MessageBoxButtons.OK,
                        MessageBoxIcon.Warning
                    );
                }
            }
            catch (Exception ex)
            {
                MessageBox.Show("Failed to load archive data.\n\n" + ex.Message);
            }
            finally
            {
                // -------- Unlock UI --------
                btnArchive.Enabled = true;
                cmbRetentionDays.Enabled = true;
                btn_Search.Enabled = true;
                btn_ExportToExcel.Enabled = true;
            }
        }
    }
}
