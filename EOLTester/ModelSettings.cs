using System;
using System.Collections.Generic;
using System.Configuration;
using System.Data;
using System.Data.OleDb;
using System.Drawing;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using System.Windows.Forms;

namespace EOLTester
{
    public partial class ModelSettings : Form
    {
        private List<string> partLabelsList = new List<string>();
        private List<string> usedPLCAddresses = new List<string>();
        private string[] programSelectionArray;
        private string[] barcodePrintFileNamesArray;

        private string action = null;
        private string selectedPartNumber = null;
        private string user = string.Empty;
        private DataTable plcAddressDataTable = new DataTable();
        private DataTable barcodePrintFileNamesDataTable = new DataTable();

        public ModelSettings()
        {
            InitializeComponent();
            statusStrip1.Padding = new Padding(statusStrip1.Padding.Left, statusStrip1.Padding.Top, statusStrip1.Padding.Left, statusStrip1.Padding.Bottom);
        }

        private void ModelSettings_Load(object sender, EventArgs e)
        {
            //user = "Test";
            LoginForm frm = new LoginForm();
            if (frm.ShowDialog() == DialogResult.OK)
            {
                user = frm.UserName;

                //MessageBox.Show("Logged in User Name: " + user);

                if (Common.Utils.getPixels(10M) == 0)
                {
                    MessageBox.Show("Monitor/Screen Size is NOT set. Please go to COMPort Settings Form and update Screen Size.");
                    this.Close();
                }

                var configSettings = ConfigurationManager.OpenExeConfiguration(ConfigurationUserLevel.None);
                var settings = configSettings.AppSettings.Settings;

                if (settings["MACHINE_ID"] != null)
                {
                    lbl_MacID.Text = settings["MACHINE_ID"].Value;
                }

                plcAddressDataTable.Columns.Add("DISPLAY_MEMBER", typeof(string));
                plcAddressDataTable.Columns.Add("VALUE_MEMBER", typeof(string));

                barcodePrintFileNamesDataTable.Columns.AddRange(new DataColumn[2] { new DataColumn("DISPLAY_MEMBER", typeof(string)), new DataColumn("VALUE_MEMBER", typeof(string)) });
                barcodePrintFileNamesDataTable.PrimaryKey = new DataColumn[] { barcodePrintFileNamesDataTable.Columns["DISPLAY_MEMBER"] };

                // Move your controls
                Helper.ControlMover.Init(this.L0, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L1, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L2, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L3, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L4, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L5, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L6, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L7, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L8, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L9, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L10, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L11, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L12, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L13, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L14, pictureBox_PartImage);
                Helper.ControlMover.Init(this.L15, pictureBox_PartImage);

                loadPartLabels();
                display_Parts();
                loadPLCAddressesCombo();
                loadBarcodePrintFileNamesList();
            }
            else
            {
                this.Close();
            }
        }

        public void loadBarcodePrintFileNamesList()
        {
            string barcodePrintFileNames = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "BarcodePrintFileNames.txt"));
            if (barcodePrintFileNames.Length > 0)
            {
                barcodePrintFileNamesArray = barcodePrintFileNames.Split(',');
                barcodePrintFileNamesDataTable.Clear();
                DataRow dr = barcodePrintFileNamesDataTable.NewRow();
                dr[0] = " - - Select Barcode Print File Name ";
                dr[1] = "0";
                barcodePrintFileNamesDataTable.Rows.Add(dr);

                foreach (string item in barcodePrintFileNamesArray)
                    if (!barcodePrintFileNamesDataTable.Rows.Contains(item))
                    {
                        dr = barcodePrintFileNamesDataTable.NewRow();
                        dr[0] = item;
                        dr[1] = item;
                        barcodePrintFileNamesDataTable.Rows.Add(dr);
                    }
                cb_PrintFileList.DataSource = barcodePrintFileNamesDataTable;
                cb_PrintFileList.DisplayMember = "DISPLAY_MEMBER";
                cb_PrintFileList.ValueMember = "VALUE_MEMBER";
                cb_PrintFileList.SelectedIndex = 0;
            }
            else
            {
                MessageBox.Show("Barcode Print File Names text file is either missing or empty!!");
            }
        }

        public void loadPLCAddressesCombo()
        {
            string programselection = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "ProgramSelectionInPLC.txt"));
            if (programselection.Length > 0)
            {
                programSelectionArray = programselection.Split(',');
                plcAddressDataTable.Clear();
                DataRow dr = plcAddressDataTable.NewRow();
                dr[0] = " - - Select PLC Address ";
                dr[1] = "0";
                plcAddressDataTable.Rows.Add(dr);

                foreach (string item in programSelectionArray)
                    if (!usedPLCAddresses.Contains(item))
                    {
                        dr = plcAddressDataTable.NewRow();
                        dr[0] = item;
                        dr[1] = item;
                        plcAddressDataTable.Rows.Add(dr);
                    }
                cb_PLCAddress.DataSource = plcAddressDataTable;
                cb_PLCAddress.DisplayMember = "DISPLAY_MEMBER";
                cb_PLCAddress.ValueMember = "VALUE_MEMBER";
                cb_PLCAddress.SelectedIndex = 0;
            }
            else
            {
                MessageBox.Show("Program Selection text file is either missing or empty!!");
            }
        }

        public void loadPartLabels()
        {
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter(" SELECT LM_ID, LM_LABEL_NAME FROM TBL_LABEL_MASTER ORDER BY ID ", dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);

                if (dataTable.Rows.Count == 0)
                {
                    string partLabels = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "partlabels.txt"));

                    if (labelValidation(partLabels))
                    {
                        string[] partLabelsArray = partLabels.Split(',');
                        int i = 0;
                        partLabelsList.Clear();
                        foreach (string partLabel in partLabelsArray)
                        {
                            partLabelsList.Add(partLabel);
                            string labelName = "L" + i;
                            this.Controls.Find(labelName, true).FirstOrDefault().Text = partLabel;
                            i++;

                            using (OleDbConnection dbCon2 = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                            using (var cmd = dbCon2.CreateCommand())
                            {
                                cmd.CommandText = " INSERT INTO TBL_LABEL_MASTER (LM_ID, LM_LABEL_NAME, LM_X, LM_Y, LM_WIDTH, LM_HEIGHT, CREATED_BY, CREATED_DATE) " +
                                    " VALUES (@lmId, @labelName, @lmX, @lmY, @lmWidth, @lmHeight, @createdBy, @createdDate) ";
                                cmd.Parameters.AddWithValue("lmId", labelName);
                                cmd.Parameters.AddWithValue("labelName", partLabel);
                                cmd.Parameters.AddWithValue("lmX", this.Controls.Find(labelName, true).FirstOrDefault().Left);
                                cmd.Parameters.AddWithValue("lmY", this.Controls.Find(labelName, true).FirstOrDefault().Top);
                                cmd.Parameters.AddWithValue("lmWidth", this.Controls.Find(labelName, true).FirstOrDefault().Width);
                                cmd.Parameters.AddWithValue("lmHeight", this.Controls.Find(labelName, true).FirstOrDefault().Height);
                                cmd.Parameters.AddWithValue("createdBy", user);
                                cmd.Parameters.AddWithValue("createdDate", GetDateWithoutMilliseconds(DateTime.Now));
                                dbCon2.Open();
                                cmd.ExecuteNonQuery();
                            }
                        }
                    }
                    else
                    {
                        MessageBox.Show("Please verify and correct the Part Labels text file and then relaunch the settings screen...");
                    }
                }
                else if (dataTable.Rows.Count == 16)
                {
                    partLabelsList.Clear();
                    foreach (DataRow row in dataTable.Rows)
                    {
                        partLabelsList.Add(row.Field<string>("LM_LABEL_NAME"));
                        this.Controls.Find(row.Field<string>("LM_ID"), true).FirstOrDefault().Text = row.Field<string>("LM_LABEL_NAME");
                    }
                }
                else
                {
                    MessageBox.Show("Please verify the database. Something went wrong with the data...");
                }
                reset_LabelDetails();
            }
        }

        private DateTime GetDateWithoutMilliseconds(DateTime d)
        {
            return new DateTime(d.Year, d.Month, d.Day, d.Hour, d.Minute, d.Second);
        }

        private void btn_NewPart_Click(object sender, EventArgs e)
        {
            action = "ADD";
            enable_Components(action);

            dGV_Parts.ClearSelection();

            clearForm();
            dGV_Labels.Enabled = true;
        }

        private void btn_Browse_Click(object sender, EventArgs e)
        {
            DialogResult result = ofd.ShowDialog();
            if (result == DialogResult.OK)
            {
                pictureBox_PartImage.Image = Image.FromFile(ofd.FileName);
                resizePartImagePictureBoxImage();
                txt_ImageFilePath.Text = ofd.FileName;
            }
        }

        private void resizePartImagePictureBoxImage()
        {
            var imageSize = pictureBox_PartImage.Image.Size;
            var fitSize = pictureBox_PartImage.ClientSize;
            pictureBox_PartImage.SizeMode = imageSize.Width > fitSize.Width || imageSize.Height > fitSize.Height ? PictureBoxSizeMode.Zoom : PictureBoxSizeMode.CenterImage;
        }

        private void lbl_Reset_Click(object sender, EventArgs e)
        {
            repositionPartLabels();
        }

        private void repositionPartLabels()
        {
            foreach (DataGridViewRow row in dGV_Labels.Rows)
            {
                row.Cells[1].Value = string.Empty;
                row.Cells[2].Value = string.Empty;
                row.Cells[1].ReadOnly = true;
                row.Cells[2].ReadOnly = true;
            }

            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter(" SELECT LM_ID, LM_LABEL_NAME, LM_X, LM_Y, LM_WIDTH, LM_HEIGHT FROM TBL_LABEL_MASTER ", dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);
                foreach (DataRow row in dataTable.Rows)
                {
                    Label tempLabel = this.Controls.Find((string)row["LM_ID"], true).FirstOrDefault() as Label;
                    tempLabel.Location = new Point((int)row["LM_X"], (int)row["LM_Y"]);
                    tempLabel.Text = row["LM_LABEL_NAME"].ToString();
                    tempLabel.Width = (int)row["LM_WIDTH"];
                    tempLabel.Height = (int)row["LM_HEIGHT"];
                    tempLabel.AutoSize = false;
                }
            }
        }

        private void lbl_Update_Click(object sender, EventArgs e)
        {
            string partLabels = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "partlabels.txt"));

            if (labelValidation(partLabels))
            {
                string[] partLabelsArray = partLabels.Split(',');
                int i = 0;
                partLabelsList.Clear();
                foreach (string partLabel in partLabelsArray)
                {
                    partLabelsList.Add(partLabel);
                    string labelName = "L" + i;
                    this.Controls.Find(labelName, true).FirstOrDefault().Text = partLabel;
                    i++;

                    using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                    using (var cmd = dbCon.CreateCommand())
                    {
                        cmd.CommandText = " UPDATE TBL_LABEL_MASTER SET LM_LABEL_NAME = @labelName, MODIFIED_BY = @modifiedBy, " +
                            " MODIFIED_DATE = @modifiedDate WHERE LM_ID = @lmId ";
                        cmd.Parameters.AddWithValue("labelName", partLabel.Trim());
                        cmd.Parameters.AddWithValue("modifiedBy", user);
                        cmd.Parameters.AddWithValue("modifiedDate", GetDateWithoutMilliseconds(DateTime.Now));
                        cmd.Parameters.AddWithValue("lmId", labelName);
                        dbCon.Open();
                        cmd.ExecuteNonQuery();
                    }
                }
                reset_LabelDetails();
            }
            else
            {
                MessageBox.Show("Please verify and correct the Part Labels text file and then click on update(UPD)...");
            }
        }

        private bool labelValidation(string partLabels)
        {
            bool validated = false;

            if (partLabels.Length > 0)
            {
                string[] partLabelsArray = partLabels.Split(',');

                if (partLabelsArray.Length == 16)
                {
                    if (partLabelsArray.Length == partLabelsArray.Distinct().Count())
                    {
                        bool sizeIsThree = true;
                        foreach (string partLabel in partLabelsArray)
                        {
                            if (partLabel.Trim().Length != 3)
                            {
                                sizeIsThree = false;
                                break;
                            }
                        }
                        if (sizeIsThree)
                            validated = true;
                        else
                            MessageBox.Show("All Label Names in Part Labels text file MUST BE ONLY 3 CHARACTERS long.");
                    }
                    else
                    {
                        MessageBox.Show("Part Labels text file MUST NOT CONTAIN DUPLICATE label names.");
                    }
                }
                else
                {
                    MessageBox.Show("Part Labels text file MUST CONTAIN exactly 16 comma seperated label names and MUST NOT end with any character - coma, fullstop, etc...");
                }
            }
            else
            {
                MessageBox.Show("Part Labels text file is either missing or empty!!");
            }

            return validated;
        }

        private void txt_ImageFilePath_TextChanged(object sender, EventArgs e)
        {
            if (txt_ImageFilePath.Text.Length > 0)
            {
                for (int i = 0; i < 16; i++)
                    this.Controls.Find(("L" + i), true).FirstOrDefault().Enabled = true;
                lbl_Reset.Enabled = true;
            }
            else
            {
                for (int i = 0; i < 16; i++)
                    this.Controls.Find(("L" + i), true).FirstOrDefault().Enabled = false;
                lbl_Reset.Enabled = false;
            }
        }

        private void btn_Clear_Click(object sender, EventArgs e)
        {
            clearForm();
        }

        private void clearForm()
        {
            repositionPartLabels();

            txt_PartNumber.Text = string.Empty;
            txt_ModelName.Text = string.Empty;
            txt_ImageFilePath.Text = string.Empty;
            txt_ALC.Text = string.Empty;
            cb_PrintFileList.SelectedIndex = -1;
            pictureBox_PartImage.Image = null;

            txt_VendoeCode.Text = string.Empty;
            txt_EONumber.Text = string.Empty;
            txt_SpecialData.Text = string.Empty;
            txt_InitialID.Text = string.Empty;
            txt_SupplierSection.Text = string.Empty;

            loadPLCAddressesCombo();
            cb_PLCAddress.SelectedIndex = 0;

            reset_LabelDetails();

            clearSpecForm();

            dGV_Spec.DataSource = null;
            clearDGVSpec();
        }

        private void clearSpecForm()
        {
            txt_Description.Text = string.Empty;
            txt_Device.Text = string.Empty;
            txt_Unit.Text = string.Empty;
            txt_MasterSpecMin.Text = string.Empty;
            txt_MasterSpecMax.Text = string.Empty;
            txt_NormalSpecMin.Text = string.Empty;
            txt_NormalSpecMax.Text = string.Empty;
        }

        private void clearDGVSpec()
        {
            if (dGV_Spec.Rows.Count > 0)
            {
                dGV_Spec.Rows.Clear();
                dGV_Spec.Refresh();
            }
        }

        private void reset_LabelDetails()
        {
            dGV_Labels.DataSource = null;
            if (dGV_Labels.Rows.Count > 0)
            {
                dGV_Labels.Rows.Clear();
                dGV_Labels.Refresh();
            }

            int i = 0;
            partLabelsList.ForEach(partLabel => dGV_Labels.Rows.Add(partLabel, "", "", "L"+i++));

            foreach (DataGridViewRow row in dGV_Labels.Rows)
            {
                row.Cells[1].ReadOnly = true;
                row.Cells[2].ReadOnly = true;
            }

            dGV_Labels.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
            dGV_Labels.ClearSelection();
            dGV_Labels.Refresh();
        }

        private void dGV_Spec_RowPrePaint(object sender, DataGridViewRowPrePaintEventArgs e)
        {
            e.PaintParts &= ~DataGridViewPaintParts.Focus;
        }

        private void dGV_Labels_RowPrePaint(object sender, DataGridViewRowPrePaintEventArgs e)
        {
            e.PaintParts &= ~DataGridViewPaintParts.Focus;
        }

        private void dGV_Parts_RowPrePaint(object sender, DataGridViewRowPrePaintEventArgs e)
        {
            e.PaintParts &= ~DataGridViewPaintParts.Focus;
        }

        private void btn_AddSpec_Click(object sender, EventArgs e)
        {
            if (string.IsNullOrWhiteSpace(txt_Description.Text) ||
                string.IsNullOrWhiteSpace(txt_Device.Text) ||
                string.IsNullOrWhiteSpace(txt_Unit.Text) ||
                string.IsNullOrWhiteSpace(txt_MasterSpecMin.Text) ||
                string.IsNullOrWhiteSpace(txt_MasterSpecMax.Text) ||
                string.IsNullOrWhiteSpace(txt_NormalSpecMin.Text) ||
                string.IsNullOrWhiteSpace(txt_NormalSpecMax.Text))
            {
                MessageBox.Show("Please fill all the details and then click on ADD button.");
            }
            else
            {
                if (valueExistsInTheGrid(dGV_Spec, "MS_DEVICE", txt_Device.Text))
                {
                    MessageBox.Show("Device already exists...");
                }
                else if (dGV_Spec.Rows.Count == 8)
                {
                    MessageBox.Show("Cannot add more that eight devices...");
                }
                else
                {
                    dGV_Spec.Rows.Add(txt_Description.Text.Trim(), txt_Device.Text.Trim(), txt_Unit.Text.Trim(), txt_MasterSpecMin.Text.Trim(), txt_MasterSpecMax.Text.Trim(), txt_NormalSpecMin.Text.Trim(), txt_NormalSpecMax.Text.Trim());

                    clearSpecForm();
                    dGV_Spec.ClearSelection();
                }

                if (dGV_Spec.Rows.Count > 0)
                    btn_RemoveSpec.Enabled = true;
            }
        }

        private bool valueExistsInTheGrid(DataGridView dgv, string colName, string value)
        {
            foreach(DataGridViewRow row in dgv.Rows)
                if (row.Cells[colName].Value.Equals(value.Trim()))
                    return true;
            return false;
        }

        private void btn_RemoveSpec_Click(object sender, EventArgs e)
        {
            foreach (DataGridViewRow row in dGV_Spec.SelectedRows)
                dGV_Spec.Rows.RemoveAt(row.Index);

            if (dGV_Spec.Rows.Count == 0)
                btn_RemoveSpec.Enabled = false;
        }

        private void txt_SpecMinMax_KeyPress(object sender, KeyPressEventArgs e)
        {
            if (!char.IsControl(e.KeyChar) && !char.IsDigit(e.KeyChar) &&
                (e.KeyChar != '.') && (e.KeyChar != '-'))
            {
                e.Handled = true;
            }

            // only allow one decimal point
            if ((e.KeyChar == '.') && ((sender as TextBox).Text.IndexOf('.') > -1))
            {
                e.Handled = true;
            }

            // only allow two decimal places
            if (Regex.IsMatch((sender as TextBox).Text, @"\.\d\d") && e.KeyChar != 8)
            {
                e.Handled = true;
            }
        }

        private void insertData()
        {
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText = " INSERT INTO TBL_MODEL_MASTER (MM_PART_NUMBER, MM_MODEL_NAME, MM_ALC_CODE, MM_PLC_ADDRESS, MM_BARCODE_PRN_FILE_NAME, " +
                    " MM_IMAGE_PATH, MM_VENDOR_CODE, MM_EO_NUMBER, MM_SPECIAL_DATA, MM_INITIAL_ID, MM_SUPPLIER_SECTION, " +
                    " MM_CREATED_BY, MM_CREATED_DATE, MM_MODIFIED_BY, MM_MODIFIED_DATE, MM_STATUS) " +
                    " VALUES (@partNumber, @modelName, @alc, @plcAddress, @barcodePrintFileName, " +
                    " @imgPath, @vendorCode, @eoNumber, @specialData, @initialID, @supplierSection, " +
                    " @createdBy, @createdDate, @modifiedBy, @modifiedDate, @status) ";
                cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text.Trim());
                cmd.Parameters.AddWithValue("modelName", txt_ModelName.Text.Trim());
                cmd.Parameters.AddWithValue("alc", txt_ALC.Text.Trim().ToUpper());
                cmd.Parameters.AddWithValue("plcAddress", cb_PLCAddress.SelectedValue.ToString());
                cmd.Parameters.AddWithValue("barcodePrintFileName", cb_PrintFileList.SelectedValue.ToString());
                cmd.Parameters.AddWithValue("imgPath", txt_ImageFilePath.Text);
                cmd.Parameters.AddWithValue("vendorCode", txt_VendoeCode.Text.Trim());
                cmd.Parameters.AddWithValue("eoNumber", txt_EONumber.Text.Trim());
                cmd.Parameters.AddWithValue("specialData", txt_SpecialData.Text.Trim());
                cmd.Parameters.AddWithValue("initialID", txt_InitialID.Text.Trim());
                cmd.Parameters.AddWithValue("supplierSection", txt_SupplierSection.Text.Trim());
                cmd.Parameters.AddWithValue("createdBy", user);
                cmd.Parameters.AddWithValue("createdDate", GetDateWithoutMilliseconds(DateTime.Now));
                cmd.Parameters.AddWithValue("modifiedBy", user);
                cmd.Parameters.AddWithValue("modifiedDate", GetDateWithoutMilliseconds(DateTime.Now));
                cmd.Parameters.AddWithValue("status", true);
                dbCon.Open();
                cmd.ExecuteNonQuery();
            }

            foreach (DataGridViewRow row in dGV_Spec.Rows)
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " INSERT INTO TBL_MODEL_SPECIFICATION (MS_PART_NUMBER, MS_DESCRIPTION, MS_DEVICE, MS_UNIT, MS_MASTER_MIN, MS_MASTER_MAX, MS_NORMAL_MIN, MS_NORMAL_MAX) " +
                        " VALUES (@partNumber, @desc, @device, @unit, @masterMin, @masterMax, @normalMin, @normalMax) ";
                    cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text.Trim());
                    cmd.Parameters.AddWithValue("desc", row.Cells["MS_DESCRIPTION"].Value.ToString());
                    cmd.Parameters.AddWithValue("device", row.Cells["MS_DEVICE"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("unit", row.Cells["MS_UNIT"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("masterMin", row.Cells["MS_MASTER_MIN"].Value.ToString());
                    cmd.Parameters.AddWithValue("masterMax", row.Cells["MS_MASTER_MAX"].Value.ToString());
                    cmd.Parameters.AddWithValue("normalMin", row.Cells["MS_NORMAL_MIN"].Value.ToString());
                    cmd.Parameters.AddWithValue("normalMax", row.Cells["MS_NORMAL_MAX"].Value.ToString());
                    dbCon.Open();
                    cmd.ExecuteNonQuery();
                }

            int i = 0;
            foreach (DataGridViewRow row in dGV_Labels.Rows)
            {
                string labelName = "L" + i;
                var cvt = new FontConverter();
                string fontString = cvt.ConvertToString(this.Controls.Find(labelName, true).FirstOrDefault().Font);
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " INSERT INTO TBL_MODEL_LABEL_DETAILS (MLD_LABEL_ID, MLD_PART_NUMBER, MLD_ON_STATUS, MLD_OFF_STATUS, MLD_X, MLD_Y, MLD_FONT) " +
                        " VALUES (@labelId, @partNumber, @onStatus, @offStatus, @x, @y, @font) ";
                    cmd.Parameters.AddWithValue("labelId", labelName);
                    cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text.Trim());
                    cmd.Parameters.AddWithValue("onStatus", row.Cells["MLD_ON_STATUS"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("offStatus", row.Cells["MLD_OFF_STATUS"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("x", this.Controls.Find(labelName, true).FirstOrDefault().Left);
                    cmd.Parameters.AddWithValue("y", this.Controls.Find(labelName, true).FirstOrDefault().Top);
                    cmd.Parameters.AddWithValue("font", fontString);
                    dbCon.Open();
                    cmd.ExecuteNonQuery();
                }
                i++;
            }

            MessageBox.Show("Record Inserted Successfully");
            display_Parts();
            Disable_Components();
            btn_NewPart.Enabled = true;
            btn_Save.Enabled = false;
            btn_Browse.Enabled = false;
            clearForm();
        }

        private void display_Parts()
        {
            usedPLCAddresses.Clear();
            dGV_Parts.DataSource = null;
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT * FROM TBL_MODEL_MASTER WHERE MM_STATUS = " + true, dbCon);
                DataTable dataTable = new DataTable();
                adapter.Fill(dataTable);

                dGV_Parts.AutoGenerateColumns = false;
                dGV_Parts.DataSource = dataTable;
                dGV_Parts.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
                dGV_Parts.ClearSelection();
            }

            int i = 1;
            foreach (DataGridViewRow row in dGV_Parts.Rows)
            {
                row.Cells["SlNo"].Value = i++;
                if (!string.IsNullOrWhiteSpace(row.Cells["MM_PLC_ADDRESS"].Value.ToString()))
                    usedPLCAddresses.Add(row.Cells["MM_PLC_ADDRESS"].Value.ToString());
            }
        }

        private void updateData()
        {
            // Updating Part Details table
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText = " UPDATE TBL_MODEL_MASTER SET MM_MODEL_NAME = @modelName, MM_PLC_ADDRESS = @plcAddress, MM_BARCODE_PRN_FILE_NAME = @barcodePrintFileName, " +
                    " MM_IMAGE_PATH = @imgPath, MM_BARCODE_TYPE = @barcodeType, MM_VENDOR_CODE = @vendorCode, MM_EO_NUMBER = @eoNumber, MM_SPECIAL_DATA = @specialData, " +
                    " MM_INITIAL_ID = @initialID, MM_SUPPLIER_SECTION = @supplierSection, MM_MODIFIED_BY = @modifiedBy, MM_MODIFIED_DATE = @modifiedDate " +
                    " WHERE MM_PART_NUMBER = @partNumber ";
                cmd.Parameters.AddWithValue("modelName", txt_ModelName.Text.Trim());
                cmd.Parameters.AddWithValue("plcAddress", cb_PLCAddress.SelectedValue.ToString());
                cmd.Parameters.AddWithValue("barcodePrintFileName", cb_PrintFileList.SelectedValue.ToString());
                cmd.Parameters.AddWithValue("imgPath", txt_ImageFilePath.Text);
                cmd.Parameters.AddWithValue("vendorCode", txt_VendoeCode.Text.Trim());
                cmd.Parameters.AddWithValue("eoNumber", txt_EONumber.Text.Trim());
                cmd.Parameters.AddWithValue("specialData", txt_SpecialData.Text.Trim());
                cmd.Parameters.AddWithValue("initialID", txt_InitialID.Text.Trim());
                cmd.Parameters.AddWithValue("supplierSection", txt_SupplierSection.Text.Trim());
                cmd.Parameters.AddWithValue("modifiedBy", user);
                cmd.Parameters.AddWithValue("modifiedDate", GetDateWithoutMilliseconds(DateTime.Now));
                cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text);
                dbCon.Open();
                cmd.ExecuteNonQuery();
            }

            // Delete existing rows and insert new rows in part specification table
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText = " DELETE FROM TBL_MODEL_SPECIFICATION WHERE MS_PART_NUMBER = @partNumber ";
                cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text);
                dbCon.Open();
                cmd.ExecuteNonQuery();
            }

            foreach (DataGridViewRow row in dGV_Spec.Rows)
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " INSERT INTO TBL_MODEL_SPECIFICATION (MS_PART_NUMBER, MS_DESCRIPTION, MS_DEVICE, MS_UNIT, MS_MASTER_MIN, MS_MASTER_MAX, MS_NORMAL_MIN, MS_NORMAL_MAX) " +
                        " VALUES (@partNumber, @desc, @device, @unit, @masterMin, @masterMax, @normalMin, @normalMax) ";
                    cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text.Trim());
                    cmd.Parameters.AddWithValue("desc", row.Cells["MS_DESCRIPTION"].Value.ToString());
                    cmd.Parameters.AddWithValue("device", row.Cells["MS_DEVICE"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("unit", row.Cells["MS_UNIT"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("masterMin", row.Cells["MS_MASTER_MIN"].Value.ToString());
                    cmd.Parameters.AddWithValue("masterMax", row.Cells["MS_MASTER_MAX"].Value.ToString());
                    cmd.Parameters.AddWithValue("normalMin", row.Cells["MS_NORMAL_MIN"].Value.ToString());
                    cmd.Parameters.AddWithValue("normalMax", row.Cells["MS_NORMAL_MAX"].Value.ToString());
                    dbCon.Open();
                    cmd.ExecuteNonQuery();
                }

            // Delete existing rows and insert new rows in part label details table
            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            using (var cmd = dbCon.CreateCommand())
            {
                cmd.CommandText = " DELETE FROM TBL_MODEL_LABEL_DETAILS WHERE MLD_PART_NUMBER = @partNumber ";
                cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text);
                dbCon.Open();
                cmd.ExecuteNonQuery();
            }

            int i = 0;
            foreach (DataGridViewRow row in dGV_Labels.Rows)
            {
                string labelName = "L" + i;
                var cvt = new FontConverter();
                string fontString = cvt.ConvertToString(this.Controls.Find(labelName, true).FirstOrDefault().Font);
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " INSERT INTO TBL_MODEL_LABEL_DETAILS (MLD_LABEL_ID, MLD_PART_NUMBER, MLD_ON_STATUS, MLD_OFF_STATUS, MLD_X, MLD_Y, MLD_FONT) " +
                        " VALUES (@labelId, @partNumber, @onStatus, @offStatus, @x, @y, @font) ";
                    cmd.Parameters.AddWithValue("labelId", labelName);
                    cmd.Parameters.AddWithValue("partNumber", txt_PartNumber.Text.Trim());
                    cmd.Parameters.AddWithValue("onStatus", row.Cells["MLD_ON_STATUS"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("offStatus", row.Cells["MLD_OFF_STATUS"].Value.ToString().Trim());
                    cmd.Parameters.AddWithValue("x", this.Controls.Find(labelName, true).FirstOrDefault().Left);
                    cmd.Parameters.AddWithValue("y", this.Controls.Find(labelName, true).FirstOrDefault().Top);
                    cmd.Parameters.AddWithValue("font", fontString);
                    dbCon.Open();
                    cmd.ExecuteNonQuery();
                }
                i++;
            }

            MessageBox.Show("Record Updated Successfully");
            display_Parts();
            Disable_Components();
            btn_NewPart.Enabled = true;
            btn_Save.Enabled = false;
            btn_Browse.Enabled = false;
            clearForm();
        }

        private bool isPartOrALCExists()
        {
            DataTable dataTable = new DataTable();

            using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
            {
                dbCon.Open();
                OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT * FROM TBL_MODEL_MASTER", dbCon);
                adapter.Fill(dataTable);
            }

            bool partNumberExists = dataTable.Select().ToList().Exists(row => row["MM_PART_NUMBER"].ToString().ToUpper() == txt_PartNumber.Text.ToString().ToUpper());
            bool alcExists = dataTable.Select().ToList().Exists(row => row["MM_ALC_CODE"].ToString().ToUpper() == txt_ALC.Text.ToString().ToUpper());

            return (partNumberExists || alcExists);
        }

        private void btn_Save_Click(object sender, EventArgs e)
        {
            // Validate Part Details
            // Validate Spec Details
            // Vaidate Label Details
            if (validatePartDetails() && validateSpecDetails() && validateLabelDetails())
            {
                if (action.Equals("ADD"))
                    if (isPartOrALCExists())
                        MessageBox.Show("Part Number/ALC Code already exists in the database");
                    else
                        insertData();
                else if (action.Equals("EDIT"))
                    updateData();
            }
        }

        private bool validatePartDetails()
        {
            if (string.IsNullOrWhiteSpace(txt_PartNumber.Text) ||
                string.IsNullOrWhiteSpace(txt_ModelName.Text) ||
                string.IsNullOrWhiteSpace(txt_ALC.Text) ||
                string.IsNullOrWhiteSpace(txt_ImageFilePath.Text) ||
                cb_PLCAddress.SelectedIndex < 1 ||
                cb_PrintFileList.SelectedIndex < 1)
            {
                MessageBox.Show("Please make sure all details are properly filled under Part Details section...");
                return false;
            }
            return true;
        }

        private bool validateSpecDetails()
        {
            if (dGV_Spec.Rows.Count == 0)
            {
                MessageBox.Show("At least one specification detail need to be entered...");
                return false;
            }
            return true;
        }

        private bool validateLabelDetails()
        {
            bool isFilled = false;

            foreach (DataGridViewRow row in dGV_Labels.Rows)
            {
                if (!string.IsNullOrWhiteSpace(row.Cells["MLD_ON_STATUS"].Value.ToString()))
                {
                    isFilled = true;
                    break;
                }
            }

            if(!isFilled)
            {
                MessageBox.Show("Please make sure at least one label information is filled under Label Details section...");
                return false;
            }

            return true;
        }

        private void Label_LocationChanged(object sender, EventArgs e)
        {
            int index = Convert.ToInt16(((sender as Label).Name).Substring(1));
            dGV_Labels.Rows[index].Cells[2].Value = (sender as Label).Text;
            dGV_Labels.Rows[index].Cells[1].ReadOnly = false;
            dGV_Labels.Rows[index].Cells[2].ReadOnly = false;
        }

        private void btn_Edit_Click(object sender, EventArgs e)
        {
            action = "EDIT";
            enable_Components(action);
        }

        private void enable_Components(String action)
        {
            if (action.Equals("ADD"))
            {
                txt_PartNumber.Enabled = true;
                txt_ModelName.Enabled = true;
                txt_ALC.Enabled = true;
                cb_PrintFileList.Enabled = true;
                cb_PLCAddress.Enabled = true;

                txt_Description.Enabled = true;
                txt_Device.Enabled = true;
                txt_Unit.Enabled = true;
                txt_MasterSpecMin.Enabled = true;
                txt_MasterSpecMax.Enabled = true;
                txt_NormalSpecMin.Enabled = true;
                txt_NormalSpecMax.Enabled = true;

                reset_LabelDetails();
                dGV_Labels.Enabled = true;

                btn_NewPart.Enabled = false;
                btn_Save.Enabled = true;
                btn_Edit.Enabled = false;
                btn_Browse.Enabled = true;
                btn_Delete.Enabled = false;
                btn_Clear.Enabled = true;
                btn_AddSpec.Enabled = true;
                btn_RemoveSpec.Enabled = false;
            }
            else if (action.Equals("EDIT"))
            {
                txt_ModelName.Enabled = true;
                cb_PrintFileList.Enabled = true;
                cb_PLCAddress.Enabled = true;

                txt_Description.Enabled = true;
                txt_Device.Enabled = true;
                txt_Unit.Enabled = true;
                txt_MasterSpecMin.Enabled = true;
                txt_MasterSpecMax.Enabled = true;
                txt_NormalSpecMin.Enabled = true;
                txt_NormalSpecMax.Enabled = true;

                dGV_Labels.Enabled = true;

                btn_NewPart.Enabled = false;
                btn_Save.Enabled = true;
                btn_Edit.Enabled = false;
                btn_Browse.Enabled = true;
                btn_Delete.Enabled = false;
                btn_Clear.Enabled = true;
                btn_AddSpec.Enabled = true;
                btn_RemoveSpec.Enabled = true;
            }
        }

        private void btn_Delete_Click(object sender, EventArgs e)
        {
            string message = "Are you sure, you want to delete " + selectedPartNumber + " Part Number from the database?";
            string title = "Confirm Deletion";
            MessageBoxButtons buttons = MessageBoxButtons.OKCancel;
            DialogResult result = MessageBox.Show(message, title, buttons, MessageBoxIcon.Warning);

            if (result == DialogResult.Cancel)
            {
                return;
            }
            else if (result == DialogResult.OK)
            {
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                using (var cmd = dbCon.CreateCommand())
                {
                    cmd.CommandText = " UPDATE TBL_MODEL_MASTER SET MM_STATUS = @isActive, MM_MODIFIED_BY = @modifiedBy, MM_MODIFIED_DATE = @modifiedDate  WHERE MM_PART_NUMBER = @partNumber ";
                    cmd.Parameters.AddWithValue("isActive", false);
                    cmd.Parameters.AddWithValue("modifiedBy", user);
                    cmd.Parameters.AddWithValue("modifiedDate", GetDateWithoutMilliseconds(DateTime.Now));
                    cmd.Parameters.AddWithValue("partNumber", selectedPartNumber);
                    dbCon.Open();
                    cmd.ExecuteNonQuery();
                    MessageBox.Show("Record Deleted Successfully");
                }
                display_Parts();
                clearForm();
                btn_NewPart.Enabled = true;
                btn_Delete.Enabled = false;
                btn_Edit.Enabled = false;
                btn_Browse.Enabled = false;
                btn_Save.Enabled = false;
                btn_Clear.Enabled = false;

                btn_AddSpec.Enabled = false;
                btn_RemoveSpec.Enabled = false;
            }
        }

        private void dGV_Parts_CellMouseClick(object sender, DataGridViewCellMouseEventArgs e)
        {
            if (e.RowIndex >= 0)
            {
                DataGridViewRow row = dGV_Parts.Rows[e.RowIndex];
                string imagePath = row.Cells["MM_IMAGE_PATH"].Value.ToString();
                string barcodePrintFileName = row.Cells["MM_BARCODE_PRN_FILE_NAME"].Value.ToString();
                string plcAddress = row.Cells["MM_PLC_ADDRESS"].Value.ToString().Trim();

                txt_PartNumber.Text = row.Cells["MM_PART_NUMBER"].Value.ToString();
                selectedPartNumber = row.Cells["MM_PART_NUMBER"].Value.ToString();
                txt_ModelName.Text = row.Cells["MM_MODEL_NAME"].Value.ToString();
                txt_ALC.Text = row.Cells["MM_ALC_CODE"].Value.ToString();

                if (!string.IsNullOrEmpty(barcodePrintFileName))
                    cb_PrintFileList.SelectedIndex = cb_PrintFileList.FindString(barcodePrintFileName);

                loadPLCAddressesCombo();
                if (!string.IsNullOrWhiteSpace(plcAddress))
                {
                    DataRow dr = plcAddressDataTable.NewRow();
                    dr[0] = plcAddress;
                    dr[1] = plcAddress;
                    plcAddressDataTable.Rows.Add(dr);
                    cb_PLCAddress.DataSource = plcAddressDataTable;
                    cb_PLCAddress.SelectedIndex = cb_PLCAddress.FindString(plcAddress);
                }

                txt_ImageFilePath.Text = imagePath;
                pictureBox_PartImage.Image = Image.FromFile(imagePath);
                resizePartImagePictureBoxImage();
                txt_VendoeCode.Text = row.Cells["MM_VENDOR_CODE"].Value.ToString();
                txt_EONumber.Text = row.Cells["MM_EO_NUMBER"].Value.ToString();
                txt_SpecialData.Text = row.Cells["MM_SPECIAL_DATA"].Value.ToString();
                txt_InitialID.Text = row.Cells["MM_INITIAL_ID"].Value.ToString();
                txt_SupplierSection.Text = row.Cells["MM_SUPPLIER_SECTION"].Value.ToString();

                clearDGVSpec();
                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                {
                    dbCon.Open();
                    OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT * FROM TBL_MODEL_SPECIFICATION WHERE MS_PART_NUMBER = '" + selectedPartNumber + "' ORDER BY ID", dbCon);
                    DataTable dataTable = new DataTable();
                    adapter.Fill(dataTable);

                    foreach (DataRow dTRow in dataTable.Rows)
                    {
                        dGV_Spec.Rows.Add(dTRow.Field<string>("MS_DESCRIPTION"), dTRow.Field<string>("MS_DEVICE"), dTRow.Field<string>("MS_UNIT"), dTRow.Field<string>("MS_MASTER_MIN"), dTRow.Field<string>("MS_MASTER_MAX"), dTRow.Field<string>("MS_NORMAL_MIN"), dTRow.Field<string>("MS_NORMAL_MAX"));
                    }
                    dGV_Spec.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
                    dGV_Spec.ClearSelection();
                }

                using (OleDbConnection dbCon = new OleDbConnection(Properties.Settings.Default.DBConnectionString))
                {
                    dbCon.Open();
                    OleDbDataAdapter adapter = new OleDbDataAdapter("SELECT * FROM TBL_MODEL_LABEL_DETAILS WHERE MLD_PART_NUMBER = '" + selectedPartNumber + "' ORDER BY ID", dbCon);
                    DataTable dataTable = new DataTable();
                    adapter.Fill(dataTable);

                    int i = 0;
                    foreach (DataRow dTRow in dataTable.Rows)
                    {
                        this.Controls.Find((string)dTRow["MLD_LABEL_ID"], true).FirstOrDefault().Location = new Point((int)dTRow["MLD_X"], (int)dTRow["MLD_Y"]);
                        dGV_Labels.Rows[i].Cells[1].Value = dTRow.Field<string>("MLD_ON_STATUS");
                        dGV_Labels.Rows[i].Cells[2].Value = dTRow.Field<string>("MLD_OFF_STATUS");
                        i++;
                    }
                    dGV_Labels.AlternatingRowsDefaultCellStyle.BackColor = Color.FromArgb(238, 239, 249);
                    dGV_Labels.ClearSelection();
                    dGV_Labels.Enabled = false;
                }

                btn_NewPart.Enabled = true;
                btn_Edit.Enabled = true;
                btn_Delete.Enabled = true;
                btn_Browse.Enabled = false;
                btn_Save.Enabled = false;
                Disable_Components();
            }
        }

        private void Disable_Components()
        {
            txt_PartNumber.Enabled = false;
            txt_ModelName.Enabled = false;
            txt_ALC.Enabled = false;
            dGV_Labels.Enabled = false;

            txt_VendoeCode.Enabled = false;
            txt_EONumber.Enabled = false;
            txt_SpecialData.Enabled = false;
            txt_InitialID.Enabled = false;
            txt_SupplierSection.Enabled = false;

            cb_PLCAddress.Enabled = false;
            cb_PrintFileList.Enabled = false;
        }

        private void dGV_Labels_CellValueChanged(object sender, DataGridViewCellEventArgs e)
        {
            if (e.RowIndex >= 0 && e.ColumnIndex == 2)
            {
                this.Controls.Find(dGV_Labels.Rows[e.RowIndex].Cells["LM_ID"].Value.ToString(), true).FirstOrDefault().Text = dGV_Labels.Rows[e.RowIndex].Cells[e.ColumnIndex].Value.ToString();
                (this.Controls.Find(dGV_Labels.Rows[e.RowIndex].Cells["LM_ID"].Value.ToString(), true).FirstOrDefault() as Label).AutoSize = true;
            }
        }
    }
}
