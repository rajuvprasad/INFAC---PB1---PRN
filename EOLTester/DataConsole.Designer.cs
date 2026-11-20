namespace EOLTester
{
    partial class DataConsole
    {
        /// <summary>
        /// Required designer variable.
        /// </summary>
        private System.ComponentModel.IContainer components = null;

        /// <summary>
        /// Clean up any resources being used.
        /// </summary>
        /// <param name="disposing">true if managed resources should be disposed; otherwise, false.</param>
        protected override void Dispose(bool disposing)
        {
            if (disposing && (components != null))
            {
                components.Dispose();
            }
            base.Dispose(disposing);
        }

        #region Windows Form Designer generated code

        /// <summary>
        /// Required method for Designer support - do not modify
        /// the contents of this method with the code editor.
        /// </summary>
        private void InitializeComponent()
        {
            this.components = new System.ComponentModel.Container();
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(DataConsole));
            System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle5 = new System.Windows.Forms.DataGridViewCellStyle();
            System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle6 = new System.Windows.Forms.DataGridViewCellStyle();
            this.splitContainer1 = new System.Windows.Forms.SplitContainer();
            this.panel1 = new System.Windows.Forms.Panel();
            this.archiveDataGroupBox = new System.Windows.Forms.GroupBox();
            this.label6 = new System.Windows.Forms.Label();
            this.lblArchiveRecords = new System.Windows.Forms.Label();
            this.lblTotalRecords = new System.Windows.Forms.Label();
            this.lblCutoffDate = new System.Windows.Forms.Label();
            this.lblOldestRecordDate = new System.Windows.Forms.Label();
            this.label1 = new System.Windows.Forms.Label();
            this.label2 = new System.Windows.Forms.Label();
            this.btnArchive = new System.Windows.Forms.Button();
            this.label3 = new System.Windows.Forms.Label();
            this.cmbRetentionDays = new System.Windows.Forms.ComboBox();
            this.label4 = new System.Windows.Forms.Label();
            this.label5 = new System.Windows.Forms.Label();
            this.searchCriteriaGroupBox = new System.Windows.Forms.GroupBox();
            this.lbl_PartNumber = new System.Windows.Forms.Label();
            this.btn_Search = new System.Windows.Forms.Button();
            this.lbl_StartDate = new System.Windows.Forms.Label();
            this.btn_ExportToExcel = new System.Windows.Forms.Button();
            this.dateTimePicker_StartDate = new System.Windows.Forms.DateTimePicker();
            this.cb_PartStatus = new System.Windows.Forms.ComboBox();
            this.lbl_EndDate = new System.Windows.Forms.Label();
            this.cb_Result = new System.Windows.Forms.ComboBox();
            this.dateTimePicker_EndDate = new System.Windows.Forms.DateTimePicker();
            this.cb_PartNumber = new System.Windows.Forms.ComboBox();
            this.lbl_PartStatus = new System.Windows.Forms.Label();
            this.lbl_Result = new System.Windows.Forms.Label();
            this.panel11 = new System.Windows.Forms.Panel();
            this.pictureBox5 = new System.Windows.Forms.PictureBox();
            this.lbl_MacID = new System.Windows.Forms.Label();
            this.label7 = new System.Windows.Forms.Label();
            this.statusStrip1 = new System.Windows.Forms.StatusStrip();
            this.toolStripStatusLabel1 = new System.Windows.Forms.ToolStripStatusLabel();
            this.dgv_Report = new System.Windows.Forms.DataGridView();
            this.SlNo = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_MACHINE_ID = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_EMPLOYEE_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.MM_PART_NUMBER = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.MM_ALC_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_LOT_NUMBER = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_TRACEABILITY_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_RECORD_DATE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.L1 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.L2 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.L3 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.L4 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.P1 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.P2 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.P3 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.P4 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.CAM1 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.CAM2 = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_OVERALL_STATUS = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.TD_BARCODE_SCAN_RESULT = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.toolTip1 = new System.Windows.Forms.ToolTip(this.components);
            ((System.ComponentModel.ISupportInitialize)(this.splitContainer1)).BeginInit();
            this.splitContainer1.Panel1.SuspendLayout();
            this.splitContainer1.Panel2.SuspendLayout();
            this.splitContainer1.SuspendLayout();
            this.panel1.SuspendLayout();
            this.archiveDataGroupBox.SuspendLayout();
            this.searchCriteriaGroupBox.SuspendLayout();
            this.panel11.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox5)).BeginInit();
            this.statusStrip1.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.dgv_Report)).BeginInit();
            this.SuspendLayout();
            // 
            // splitContainer1
            // 
            this.splitContainer1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.splitContainer1.FixedPanel = System.Windows.Forms.FixedPanel.Panel1;
            this.splitContainer1.IsSplitterFixed = true;
            this.splitContainer1.Location = new System.Drawing.Point(0, 0);
            this.splitContainer1.Margin = new System.Windows.Forms.Padding(0);
            this.splitContainer1.Name = "splitContainer1";
            this.splitContainer1.Orientation = System.Windows.Forms.Orientation.Horizontal;
            // 
            // splitContainer1.Panel1
            // 
            this.splitContainer1.Panel1.Controls.Add(this.panel1);
            this.splitContainer1.Panel1.Controls.Add(this.panel11);
            // 
            // splitContainer1.Panel2
            // 
            this.splitContainer1.Panel2.Controls.Add(this.statusStrip1);
            this.splitContainer1.Panel2.Controls.Add(this.dgv_Report);
            this.splitContainer1.Size = new System.Drawing.Size(1904, 1041);
            this.splitContainer1.SplitterDistance = 250;
            this.splitContainer1.SplitterWidth = 2;
            this.splitContainer1.TabIndex = 0;
            // 
            // panel1
            // 
            this.panel1.BackColor = System.Drawing.Color.White;
            this.panel1.Controls.Add(this.archiveDataGroupBox);
            this.panel1.Controls.Add(this.searchCriteriaGroupBox);
            this.panel1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.panel1.Location = new System.Drawing.Point(0, 57);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(1904, 193);
            this.panel1.TabIndex = 7;
            // 
            // archiveDataGroupBox
            // 
            this.archiveDataGroupBox.BackColor = System.Drawing.Color.PaleGoldenrod;
            this.archiveDataGroupBox.Controls.Add(this.label6);
            this.archiveDataGroupBox.Controls.Add(this.lblArchiveRecords);
            this.archiveDataGroupBox.Controls.Add(this.lblTotalRecords);
            this.archiveDataGroupBox.Controls.Add(this.lblCutoffDate);
            this.archiveDataGroupBox.Controls.Add(this.lblOldestRecordDate);
            this.archiveDataGroupBox.Controls.Add(this.label1);
            this.archiveDataGroupBox.Controls.Add(this.label2);
            this.archiveDataGroupBox.Controls.Add(this.btnArchive);
            this.archiveDataGroupBox.Controls.Add(this.label3);
            this.archiveDataGroupBox.Controls.Add(this.cmbRetentionDays);
            this.archiveDataGroupBox.Controls.Add(this.label4);
            this.archiveDataGroupBox.Controls.Add(this.label5);
            this.archiveDataGroupBox.Font = new System.Drawing.Font("Bookman Old Style", 15.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.archiveDataGroupBox.ForeColor = System.Drawing.Color.Black;
            this.archiveDataGroupBox.Location = new System.Drawing.Point(955, 6);
            this.archiveDataGroupBox.Name = "archiveDataGroupBox";
            this.archiveDataGroupBox.Size = new System.Drawing.Size(937, 181);
            this.archiveDataGroupBox.TabIndex = 35;
            this.archiveDataGroupBox.TabStop = false;
            this.archiveDataGroupBox.Text = "ARCHIVE DATA (ADMIN USE ONLY)";
            // 
            // label6
            // 
            this.label6.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label6.ForeColor = System.Drawing.Color.Red;
            this.label6.Location = new System.Drawing.Point(6, 148);
            this.label6.Name = "label6";
            this.label6.Size = new System.Drawing.Size(925, 30);
            this.label6.TabIndex = 37;
            this.label6.Text = "** Please check if records to archive is within Excel row limits (1,048,575 rows)" +
    ". The CSV file will still be created but may not open fully in Excel.";
            this.label6.TextAlign = System.Drawing.ContentAlignment.MiddleRight;
            // 
            // lblArchiveRecords
            // 
            this.lblArchiveRecords.BackColor = System.Drawing.Color.LavenderBlush;
            this.lblArchiveRecords.Font = new System.Drawing.Font("Cambria", 12F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lblArchiveRecords.Location = new System.Drawing.Point(615, 113);
            this.lblArchiveRecords.Name = "lblArchiveRecords";
            this.lblArchiveRecords.Size = new System.Drawing.Size(161, 35);
            this.lblArchiveRecords.TabIndex = 36;
            this.lblArchiveRecords.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
            // 
            // lblTotalRecords
            // 
            this.lblTotalRecords.BackColor = System.Drawing.Color.LavenderBlush;
            this.lblTotalRecords.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lblTotalRecords.Location = new System.Drawing.Point(249, 114);
            this.lblTotalRecords.Name = "lblTotalRecords";
            this.lblTotalRecords.Size = new System.Drawing.Size(161, 35);
            this.lblTotalRecords.TabIndex = 35;
            this.lblTotalRecords.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
            // 
            // lblCutoffDate
            // 
            this.lblCutoffDate.BackColor = System.Drawing.Color.LavenderBlush;
            this.lblCutoffDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lblCutoffDate.Location = new System.Drawing.Point(615, 73);
            this.lblCutoffDate.Name = "lblCutoffDate";
            this.lblCutoffDate.Size = new System.Drawing.Size(161, 35);
            this.lblCutoffDate.TabIndex = 34;
            this.lblCutoffDate.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
            // 
            // lblOldestRecordDate
            // 
            this.lblOldestRecordDate.BackColor = System.Drawing.Color.LavenderBlush;
            this.lblOldestRecordDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lblOldestRecordDate.Location = new System.Drawing.Point(249, 73);
            this.lblOldestRecordDate.Name = "lblOldestRecordDate";
            this.lblOldestRecordDate.Size = new System.Drawing.Size(161, 35);
            this.lblOldestRecordDate.TabIndex = 33;
            this.lblOldestRecordDate.TextAlign = System.Drawing.ContentAlignment.MiddleLeft;
            // 
            // label1
            // 
            this.label1.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label1.Location = new System.Drawing.Point(70, 33);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(173, 35);
            this.label1.TabIndex = 26;
            this.label1.Text = "DATA RETENTION (Days):";
            this.label1.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // label2
            // 
            this.label2.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label2.Location = new System.Drawing.Point(73, 74);
            this.label2.Name = "label2";
            this.label2.Size = new System.Drawing.Size(170, 35);
            this.label2.TabIndex = 27;
            this.label2.Text = "OLDEST RECORD DATE :";
            this.label2.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // btnArchive
            // 
            this.btnArchive.BackColor = System.Drawing.Color.PaleGoldenrod;
            this.btnArchive.BackgroundImage = global::EOLTester.Properties.Resources.archive;
            this.btnArchive.BackgroundImageLayout = System.Windows.Forms.ImageLayout.Zoom;
            this.btnArchive.FlatAppearance.BorderSize = 0;
            this.btnArchive.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
            this.btnArchive.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.btnArchive.ForeColor = System.Drawing.SystemColors.ControlText;
            this.btnArchive.Location = new System.Drawing.Point(840, 74);
            this.btnArchive.Margin = new System.Windows.Forms.Padding(0);
            this.btnArchive.Name = "btnArchive";
            this.btnArchive.Size = new System.Drawing.Size(35, 35);
            this.btnArchive.TabIndex = 23;
            this.btnArchive.TabStop = false;
            this.toolTip1.SetToolTip(this.btnArchive, "Archive Data");
            this.btnArchive.UseVisualStyleBackColor = false;
            this.btnArchive.Click += new System.EventHandler(this.btnArchive_Click);
            // 
            // label3
            // 
            this.label3.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label3.Location = new System.Drawing.Point(435, 74);
            this.label3.Name = "label3";
            this.label3.Size = new System.Drawing.Size(174, 35);
            this.label3.TabIndex = 28;
            this.label3.Text = "ARCHIVE CUT-OFF DATE :";
            this.label3.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // cmbRetentionDays
            // 
            this.cmbRetentionDays.BackColor = System.Drawing.Color.PaleGoldenrod;
            this.cmbRetentionDays.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cmbRetentionDays.Font = new System.Drawing.Font("Cambria", 12F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cmbRetentionDays.FormattingEnabled = true;
            this.cmbRetentionDays.Items.AddRange(new object[] {
            "60",
            "90",
            "120"});
            this.cmbRetentionDays.Location = new System.Drawing.Point(249, 37);
            this.cmbRetentionDays.Name = "cmbRetentionDays";
            this.cmbRetentionDays.Size = new System.Drawing.Size(71, 27);
            this.cmbRetentionDays.TabIndex = 32;
            this.cmbRetentionDays.SelectedIndexChanged += new System.EventHandler(this.cmbRetentionDays_SelectedIndexChanged);
            // 
            // label4
            // 
            this.label4.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label4.Location = new System.Drawing.Point(49, 113);
            this.label4.Name = "label4";
            this.label4.Size = new System.Drawing.Size(194, 35);
            this.label4.TabIndex = 29;
            this.label4.Text = "TOTAL DATABASE RECORDS :";
            this.label4.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // label5
            // 
            this.label5.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label5.Location = new System.Drawing.Point(442, 113);
            this.label5.Name = "label5";
            this.label5.Size = new System.Drawing.Size(167, 35);
            this.label5.TabIndex = 30;
            this.label5.Text = "RECORDS TO ARCHIVE :";
            this.label5.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // searchCriteriaGroupBox
            // 
            this.searchCriteriaGroupBox.BackColor = System.Drawing.Color.PowderBlue;
            this.searchCriteriaGroupBox.Controls.Add(this.lbl_PartNumber);
            this.searchCriteriaGroupBox.Controls.Add(this.btn_Search);
            this.searchCriteriaGroupBox.Controls.Add(this.lbl_StartDate);
            this.searchCriteriaGroupBox.Controls.Add(this.btn_ExportToExcel);
            this.searchCriteriaGroupBox.Controls.Add(this.dateTimePicker_StartDate);
            this.searchCriteriaGroupBox.Controls.Add(this.cb_PartStatus);
            this.searchCriteriaGroupBox.Controls.Add(this.lbl_EndDate);
            this.searchCriteriaGroupBox.Controls.Add(this.cb_Result);
            this.searchCriteriaGroupBox.Controls.Add(this.dateTimePicker_EndDate);
            this.searchCriteriaGroupBox.Controls.Add(this.cb_PartNumber);
            this.searchCriteriaGroupBox.Controls.Add(this.lbl_PartStatus);
            this.searchCriteriaGroupBox.Controls.Add(this.lbl_Result);
            this.searchCriteriaGroupBox.Font = new System.Drawing.Font("Bookman Old Style", 15.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.searchCriteriaGroupBox.Location = new System.Drawing.Point(12, 6);
            this.searchCriteriaGroupBox.Name = "searchCriteriaGroupBox";
            this.searchCriteriaGroupBox.Size = new System.Drawing.Size(937, 181);
            this.searchCriteriaGroupBox.TabIndex = 34;
            this.searchCriteriaGroupBox.TabStop = false;
            this.searchCriteriaGroupBox.Text = "SEARCH CRITERIA";
            // 
            // lbl_PartNumber
            // 
            this.lbl_PartNumber.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_PartNumber.Location = new System.Drawing.Point(39, 38);
            this.lbl_PartNumber.Name = "lbl_PartNumber";
            this.lbl_PartNumber.Size = new System.Drawing.Size(105, 35);
            this.lbl_PartNumber.TabIndex = 26;
            this.lbl_PartNumber.Text = "PART NUMBER :";
            this.lbl_PartNumber.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // btn_Search
            // 
            this.btn_Search.BackgroundImage = global::EOLTester.Properties.Resources.search;
            this.btn_Search.BackgroundImageLayout = System.Windows.Forms.ImageLayout.Zoom;
            this.btn_Search.FlatAppearance.BorderSize = 0;
            this.btn_Search.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
            this.btn_Search.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.btn_Search.Location = new System.Drawing.Point(781, 79);
            this.btn_Search.Margin = new System.Windows.Forms.Padding(0);
            this.btn_Search.Name = "btn_Search";
            this.btn_Search.Size = new System.Drawing.Size(35, 35);
            this.btn_Search.TabIndex = 22;
            this.btn_Search.TabStop = false;
            this.toolTip1.SetToolTip(this.btn_Search, "Search");
            this.btn_Search.UseVisualStyleBackColor = false;
            this.btn_Search.Click += new System.EventHandler(this.btn_Search_Click);
            // 
            // lbl_StartDate
            // 
            this.lbl_StartDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_StartDate.Location = new System.Drawing.Point(385, 38);
            this.lbl_StartDate.Name = "lbl_StartDate";
            this.lbl_StartDate.Size = new System.Drawing.Size(93, 35);
            this.lbl_StartDate.TabIndex = 27;
            this.lbl_StartDate.Text = "START DATE :";
            this.lbl_StartDate.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // btn_ExportToExcel
            // 
            this.btn_ExportToExcel.BackColor = System.Drawing.Color.PowderBlue;
            this.btn_ExportToExcel.BackgroundImage = global::EOLTester.Properties.Resources.excelexport;
            this.btn_ExportToExcel.BackgroundImageLayout = System.Windows.Forms.ImageLayout.Zoom;
            this.btn_ExportToExcel.FlatAppearance.BorderSize = 0;
            this.btn_ExportToExcel.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
            this.btn_ExportToExcel.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.btn_ExportToExcel.ForeColor = System.Drawing.SystemColors.ControlText;
            this.btn_ExportToExcel.Location = new System.Drawing.Point(850, 79);
            this.btn_ExportToExcel.Margin = new System.Windows.Forms.Padding(0);
            this.btn_ExportToExcel.Name = "btn_ExportToExcel";
            this.btn_ExportToExcel.Size = new System.Drawing.Size(35, 35);
            this.btn_ExportToExcel.TabIndex = 23;
            this.btn_ExportToExcel.TabStop = false;
            this.toolTip1.SetToolTip(this.btn_ExportToExcel, "Export To CSV");
            this.btn_ExportToExcel.UseVisualStyleBackColor = false;
            this.btn_ExportToExcel.Click += new System.EventHandler(this.btn_ExportToExcel_Click);
            // 
            // dateTimePicker_StartDate
            // 
            this.dateTimePicker_StartDate.CalendarFont = new System.Drawing.Font("Cambria", 8.25F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_StartDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_StartDate.Location = new System.Drawing.Point(491, 42);
            this.dateTimePicker_StartDate.Name = "dateTimePicker_StartDate";
            this.dateTimePicker_StartDate.Size = new System.Drawing.Size(216, 23);
            this.dateTimePicker_StartDate.TabIndex = 25;
            this.dateTimePicker_StartDate.TabStop = false;
            this.dateTimePicker_StartDate.Value = new System.DateTime(2017, 12, 29, 0, 0, 0, 0);
            this.dateTimePicker_StartDate.ValueChanged += new System.EventHandler(this.dateTimePicker_StartDate_ValueChanged);
            // 
            // cb_PartStatus
            // 
            this.cb_PartStatus.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_PartStatus.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_PartStatus.FormattingEnabled = true;
            this.cb_PartStatus.Items.AddRange(new object[] {
            "ALL",
            "ACTIVE",
            "INACTIVE"});
            this.cb_PartStatus.Location = new System.Drawing.Point(150, 126);
            this.cb_PartStatus.Name = "cb_PartStatus";
            this.cb_PartStatus.Size = new System.Drawing.Size(121, 23);
            this.cb_PartStatus.TabIndex = 33;
            // 
            // lbl_EndDate
            // 
            this.lbl_EndDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_EndDate.Location = new System.Drawing.Point(387, 78);
            this.lbl_EndDate.Name = "lbl_EndDate";
            this.lbl_EndDate.Size = new System.Drawing.Size(100, 35);
            this.lbl_EndDate.TabIndex = 28;
            this.lbl_EndDate.Text = "END DATE :";
            this.lbl_EndDate.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // cb_Result
            // 
            this.cb_Result.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_Result.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_Result.FormattingEnabled = true;
            this.cb_Result.Items.AddRange(new object[] {
            "ALL",
            "OK",
            "NG"});
            this.cb_Result.Location = new System.Drawing.Point(150, 86);
            this.cb_Result.Name = "cb_Result";
            this.cb_Result.Size = new System.Drawing.Size(121, 23);
            this.cb_Result.TabIndex = 32;
            // 
            // dateTimePicker_EndDate
            // 
            this.dateTimePicker_EndDate.CalendarFont = new System.Drawing.Font("Cambria", 8.25F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_EndDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_EndDate.Location = new System.Drawing.Point(491, 86);
            this.dateTimePicker_EndDate.Name = "dateTimePicker_EndDate";
            this.dateTimePicker_EndDate.Size = new System.Drawing.Size(216, 23);
            this.dateTimePicker_EndDate.TabIndex = 24;
            this.dateTimePicker_EndDate.TabStop = false;
            this.dateTimePicker_EndDate.Value = new System.DateTime(2017, 12, 29, 0, 0, 0, 0);
            this.dateTimePicker_EndDate.ValueChanged += new System.EventHandler(this.dateTimePicker_EndDate_ValueChanged);
            // 
            // cb_PartNumber
            // 
            this.cb_PartNumber.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_PartNumber.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_PartNumber.FormattingEnabled = true;
            this.cb_PartNumber.Location = new System.Drawing.Point(150, 45);
            this.cb_PartNumber.Name = "cb_PartNumber";
            this.cb_PartNumber.Size = new System.Drawing.Size(199, 23);
            this.cb_PartNumber.TabIndex = 31;
            this.cb_PartNumber.SelectedIndexChanged += new System.EventHandler(this.cb_PartNumber_SelectedIndexChanged);
            // 
            // lbl_PartStatus
            // 
            this.lbl_PartStatus.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_PartStatus.Location = new System.Drawing.Point(39, 118);
            this.lbl_PartStatus.Name = "lbl_PartStatus";
            this.lbl_PartStatus.Size = new System.Drawing.Size(105, 35);
            this.lbl_PartStatus.TabIndex = 29;
            this.lbl_PartStatus.Text = "PART STATUS :";
            this.lbl_PartStatus.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // lbl_Result
            // 
            this.lbl_Result.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_Result.Location = new System.Drawing.Point(44, 78);
            this.lbl_Result.Name = "lbl_Result";
            this.lbl_Result.Size = new System.Drawing.Size(100, 35);
            this.lbl_Result.TabIndex = 30;
            this.lbl_Result.Text = "TEST RESULT :";
            this.lbl_Result.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // panel11
            // 
            this.panel11.BackColor = System.Drawing.Color.Pink;
            this.panel11.Controls.Add(this.pictureBox5);
            this.panel11.Controls.Add(this.lbl_MacID);
            this.panel11.Controls.Add(this.label7);
            this.panel11.Dock = System.Windows.Forms.DockStyle.Top;
            this.panel11.Location = new System.Drawing.Point(0, 0);
            this.panel11.Name = "panel11";
            this.panel11.Size = new System.Drawing.Size(1904, 57);
            this.panel11.TabIndex = 6;
            // 
            // pictureBox5
            // 
            this.pictureBox5.Image = ((System.Drawing.Image)(resources.GetObject("pictureBox5.Image")));
            this.pictureBox5.Location = new System.Drawing.Point(0, 1);
            this.pictureBox5.Name = "pictureBox5";
            this.pictureBox5.Size = new System.Drawing.Size(163, 54);
            this.pictureBox5.SizeMode = System.Windows.Forms.PictureBoxSizeMode.Zoom;
            this.pictureBox5.TabIndex = 48;
            this.pictureBox5.TabStop = false;
            // 
            // lbl_MacID
            // 
            this.lbl_MacID.BackColor = System.Drawing.Color.Transparent;
            this.lbl_MacID.Font = new System.Drawing.Font("Cambria", 27.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_MacID.Location = new System.Drawing.Point(1793, 1);
            this.lbl_MacID.Name = "lbl_MacID";
            this.lbl_MacID.Size = new System.Drawing.Size(105, 53);
            this.lbl_MacID.TabIndex = 47;
            this.lbl_MacID.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // label7
            // 
            this.label7.BackColor = System.Drawing.Color.Transparent;
            this.label7.Font = new System.Drawing.Font("Cambria", 27.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label7.Location = new System.Drawing.Point(709, 2);
            this.label7.Name = "label7";
            this.label7.Size = new System.Drawing.Size(489, 53);
            this.label7.TabIndex = 47;
            this.label7.Text = "EOL (END OF LINE) TESTER";
            this.label7.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // statusStrip1
            // 
            this.statusStrip1.AutoSize = false;
            this.statusStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.toolStripStatusLabel1});
            this.statusStrip1.Location = new System.Drawing.Point(0, 753);
            this.statusStrip1.Name = "statusStrip1";
            this.statusStrip1.Size = new System.Drawing.Size(1904, 36);
            this.statusStrip1.SizingGrip = false;
            this.statusStrip1.TabIndex = 266;
            this.statusStrip1.Text = "statusStrip1";
            // 
            // toolStripStatusLabel1
            // 
            this.toolStripStatusLabel1.BackColor = System.Drawing.Color.Pink;
            this.toolStripStatusLabel1.BorderSides = ((System.Windows.Forms.ToolStripStatusLabelBorderSides)((((System.Windows.Forms.ToolStripStatusLabelBorderSides.Left | System.Windows.Forms.ToolStripStatusLabelBorderSides.Top) 
            | System.Windows.Forms.ToolStripStatusLabelBorderSides.Right) 
            | System.Windows.Forms.ToolStripStatusLabelBorderSides.Bottom)));
            this.toolStripStatusLabel1.BorderStyle = System.Windows.Forms.Border3DStyle.Sunken;
            this.toolStripStatusLabel1.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripStatusLabel1.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripStatusLabel1.Name = "toolStripStatusLabel1";
            this.toolStripStatusLabel1.Size = new System.Drawing.Size(1889, 31);
            this.toolStripStatusLabel1.Spring = true;
            this.toolStripStatusLabel1.Text = "Powered By: IRACRAT TECHNOLOGIES. Contact: INFO@IRACRAT.COM, (+91) 99623 44614.  " +
    "";
            this.toolStripStatusLabel1.TextAlign = System.Drawing.ContentAlignment.MiddleRight;
            // 
            // dgv_Report
            // 
            this.dgv_Report.AllowUserToAddRows = false;
            this.dgv_Report.AllowUserToDeleteRows = false;
            this.dgv_Report.AllowUserToResizeColumns = false;
            this.dgv_Report.AllowUserToResizeRows = false;
            this.dgv_Report.AutoSizeColumnsMode = System.Windows.Forms.DataGridViewAutoSizeColumnsMode.Fill;
            this.dgv_Report.BackgroundColor = System.Drawing.SystemColors.Window;
            this.dgv_Report.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.dgv_Report.CellBorderStyle = System.Windows.Forms.DataGridViewCellBorderStyle.Raised;
            dataGridViewCellStyle5.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleCenter;
            dataGridViewCellStyle5.BackColor = System.Drawing.Color.Black;
            dataGridViewCellStyle5.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            dataGridViewCellStyle5.ForeColor = System.Drawing.Color.White;
            dataGridViewCellStyle5.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
            this.dgv_Report.ColumnHeadersDefaultCellStyle = dataGridViewCellStyle5;
            this.dgv_Report.ColumnHeadersHeight = 30;
            this.dgv_Report.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.DisableResizing;
            this.dgv_Report.Columns.AddRange(new System.Windows.Forms.DataGridViewColumn[] {
            this.SlNo,
            this.TD_MACHINE_ID,
            this.TD_EMPLOYEE_CODE,
            this.MM_PART_NUMBER,
            this.MM_ALC_CODE,
            this.TD_LOT_NUMBER,
            this.TD_TRACEABILITY_CODE,
            this.TD_RECORD_DATE,
            this.L1,
            this.L2,
            this.L3,
            this.L4,
            this.P1,
            this.P2,
            this.P3,
            this.P4,
            this.CAM1,
            this.CAM2,
            this.TD_OVERALL_STATUS,
            this.TD_BARCODE_SCAN_RESULT});
            dataGridViewCellStyle6.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleCenter;
            dataGridViewCellStyle6.BackColor = System.Drawing.SystemColors.Window;
            dataGridViewCellStyle6.Font = new System.Drawing.Font("Cambria", 8.25F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            dataGridViewCellStyle6.ForeColor = System.Drawing.SystemColors.ControlText;
            dataGridViewCellStyle6.SelectionBackColor = System.Drawing.SystemColors.Highlight;
            dataGridViewCellStyle6.SelectionForeColor = System.Drawing.SystemColors.HighlightText;
            dataGridViewCellStyle6.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
            this.dgv_Report.DefaultCellStyle = dataGridViewCellStyle6;
            this.dgv_Report.Dock = System.Windows.Forms.DockStyle.Fill;
            this.dgv_Report.EnableHeadersVisualStyles = false;
            this.dgv_Report.GridColor = System.Drawing.Color.LightGray;
            this.dgv_Report.Location = new System.Drawing.Point(0, 0);
            this.dgv_Report.Margin = new System.Windows.Forms.Padding(5);
            this.dgv_Report.MultiSelect = false;
            this.dgv_Report.Name = "dgv_Report";
            this.dgv_Report.ReadOnly = true;
            this.dgv_Report.RowHeadersVisible = false;
            this.dgv_Report.RowHeadersWidthSizeMode = System.Windows.Forms.DataGridViewRowHeadersWidthSizeMode.AutoSizeToDisplayedHeaders;
            this.dgv_Report.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.dgv_Report.Size = new System.Drawing.Size(1904, 789);
            this.dgv_Report.TabIndex = 1;
            this.dgv_Report.TabStop = false;
            // 
            // SlNo
            // 
            this.SlNo.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.SlNo.FillWeight = 329.9492F;
            this.SlNo.HeaderText = "NO";
            this.SlNo.MinimumWidth = 60;
            this.SlNo.Name = "SlNo";
            this.SlNo.ReadOnly = true;
            this.SlNo.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.SlNo.Width = 60;
            // 
            // TD_MACHINE_ID
            // 
            this.TD_MACHINE_ID.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_MACHINE_ID.DataPropertyName = "TD_MACHINE_ID";
            this.TD_MACHINE_ID.FillWeight = 80.83756F;
            this.TD_MACHINE_ID.HeaderText = "MACHINE ID";
            this.TD_MACHINE_ID.MinimumWidth = 100;
            this.TD_MACHINE_ID.Name = "TD_MACHINE_ID";
            this.TD_MACHINE_ID.ReadOnly = true;
            this.TD_MACHINE_ID.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            // 
            // TD_EMPLOYEE_CODE
            // 
            this.TD_EMPLOYEE_CODE.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_EMPLOYEE_CODE.DataPropertyName = "TD_EMPLOYEE_CODE";
            this.TD_EMPLOYEE_CODE.HeaderText = "EMPLOYEE CODE";
            this.TD_EMPLOYEE_CODE.MinimumWidth = 120;
            this.TD_EMPLOYEE_CODE.Name = "TD_EMPLOYEE_CODE";
            this.TD_EMPLOYEE_CODE.ReadOnly = true;
            this.TD_EMPLOYEE_CODE.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.TD_EMPLOYEE_CODE.Width = 120;
            // 
            // MM_PART_NUMBER
            // 
            this.MM_PART_NUMBER.DataPropertyName = "MM_PART_NUMBER";
            this.MM_PART_NUMBER.FillWeight = 80.83756F;
            this.MM_PART_NUMBER.HeaderText = "PART NUMBER";
            this.MM_PART_NUMBER.MinimumWidth = 200;
            this.MM_PART_NUMBER.Name = "MM_PART_NUMBER";
            this.MM_PART_NUMBER.ReadOnly = true;
            this.MM_PART_NUMBER.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            // 
            // MM_ALC_CODE
            // 
            this.MM_ALC_CODE.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.MM_ALC_CODE.DataPropertyName = "MM_ALC_CODE";
            this.MM_ALC_CODE.FillWeight = 80.83756F;
            this.MM_ALC_CODE.HeaderText = "ALC";
            this.MM_ALC_CODE.MinimumWidth = 80;
            this.MM_ALC_CODE.Name = "MM_ALC_CODE";
            this.MM_ALC_CODE.ReadOnly = true;
            this.MM_ALC_CODE.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.MM_ALC_CODE.Width = 80;
            // 
            // TD_LOT_NUMBER
            // 
            this.TD_LOT_NUMBER.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_LOT_NUMBER.DataPropertyName = "TD_LOT_NUMBER";
            this.TD_LOT_NUMBER.FillWeight = 80.83756F;
            this.TD_LOT_NUMBER.HeaderText = "LOT NUMBER";
            this.TD_LOT_NUMBER.MinimumWidth = 100;
            this.TD_LOT_NUMBER.Name = "TD_LOT_NUMBER";
            this.TD_LOT_NUMBER.ReadOnly = true;
            this.TD_LOT_NUMBER.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            // 
            // TD_TRACEABILITY_CODE
            // 
            this.TD_TRACEABILITY_CODE.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_TRACEABILITY_CODE.DataPropertyName = "TD_TRACEABILITY_CODE";
            this.TD_TRACEABILITY_CODE.HeaderText = "TRACEABILITY CODE";
            this.TD_TRACEABILITY_CODE.MinimumWidth = 200;
            this.TD_TRACEABILITY_CODE.Name = "TD_TRACEABILITY_CODE";
            this.TD_TRACEABILITY_CODE.ReadOnly = true;
            this.TD_TRACEABILITY_CODE.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.TD_TRACEABILITY_CODE.Width = 200;
            // 
            // TD_RECORD_DATE
            // 
            this.TD_RECORD_DATE.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_RECORD_DATE.DataPropertyName = "TD_RECORD_DATE";
            this.TD_RECORD_DATE.FillWeight = 80.83756F;
            this.TD_RECORD_DATE.HeaderText = "CREATED DATE";
            this.TD_RECORD_DATE.MinimumWidth = 200;
            this.TD_RECORD_DATE.Name = "TD_RECORD_DATE";
            this.TD_RECORD_DATE.ReadOnly = true;
            this.TD_RECORD_DATE.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.TD_RECORD_DATE.Width = 200;
            // 
            // L1
            // 
            this.L1.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.L1.DataPropertyName = "L1";
            this.L1.FillWeight = 80.83756F;
            this.L1.HeaderText = "L1";
            this.L1.MinimumWidth = 60;
            this.L1.Name = "L1";
            this.L1.ReadOnly = true;
            this.L1.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.L1.Width = 60;
            // 
            // L2
            // 
            this.L2.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.L2.DataPropertyName = "L2";
            this.L2.FillWeight = 80.83756F;
            this.L2.HeaderText = "L2";
            this.L2.MinimumWidth = 60;
            this.L2.Name = "L2";
            this.L2.ReadOnly = true;
            this.L2.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.L2.Width = 60;
            // 
            // L3
            // 
            this.L3.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.L3.DataPropertyName = "L3";
            this.L3.FillWeight = 80.83756F;
            this.L3.HeaderText = "L3";
            this.L3.MinimumWidth = 60;
            this.L3.Name = "L3";
            this.L3.ReadOnly = true;
            this.L3.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.L3.Width = 60;
            // 
            // L4
            // 
            this.L4.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.L4.DataPropertyName = "L4";
            this.L4.FillWeight = 80.83756F;
            this.L4.HeaderText = "L4";
            this.L4.MinimumWidth = 60;
            this.L4.Name = "L4";
            this.L4.ReadOnly = true;
            this.L4.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.L4.Width = 60;
            // 
            // P1
            // 
            this.P1.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.P1.DataPropertyName = "P1";
            this.P1.FillWeight = 80.83756F;
            this.P1.HeaderText = "P1";
            this.P1.MinimumWidth = 60;
            this.P1.Name = "P1";
            this.P1.ReadOnly = true;
            this.P1.Width = 60;
            // 
            // P2
            // 
            this.P2.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.P2.DataPropertyName = "P2";
            this.P2.FillWeight = 80.83756F;
            this.P2.HeaderText = "P2";
            this.P2.MinimumWidth = 60;
            this.P2.Name = "P2";
            this.P2.ReadOnly = true;
            this.P2.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.P2.Width = 60;
            // 
            // P3
            // 
            this.P3.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.P3.DataPropertyName = "P3";
            this.P3.HeaderText = "P3";
            this.P3.MinimumWidth = 60;
            this.P3.Name = "P3";
            this.P3.ReadOnly = true;
            this.P3.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.P3.Width = 60;
            // 
            // P4
            // 
            this.P4.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.P4.DataPropertyName = "p4";
            this.P4.HeaderText = "P4";
            this.P4.MinimumWidth = 60;
            this.P4.Name = "P4";
            this.P4.ReadOnly = true;
            this.P4.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.P4.Width = 60;
            // 
            // CAM1
            // 
            this.CAM1.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.CAM1.DataPropertyName = "CAM1";
            this.CAM1.HeaderText = "CAM1";
            this.CAM1.MinimumWidth = 60;
            this.CAM1.Name = "CAM1";
            this.CAM1.ReadOnly = true;
            this.CAM1.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.CAM1.Width = 60;
            // 
            // CAM2
            // 
            this.CAM2.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.CAM2.DataPropertyName = "CAM2";
            this.CAM2.HeaderText = "CAM2";
            this.CAM2.MinimumWidth = 60;
            this.CAM2.Name = "CAM2";
            this.CAM2.ReadOnly = true;
            this.CAM2.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            this.CAM2.Width = 60;
            // 
            // TD_OVERALL_STATUS
            // 
            this.TD_OVERALL_STATUS.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_OVERALL_STATUS.DataPropertyName = "TD_OVERALL_STATUS";
            this.TD_OVERALL_STATUS.FillWeight = 80.83756F;
            this.TD_OVERALL_STATUS.HeaderText = "RESULT";
            this.TD_OVERALL_STATUS.MinimumWidth = 100;
            this.TD_OVERALL_STATUS.Name = "TD_OVERALL_STATUS";
            this.TD_OVERALL_STATUS.ReadOnly = true;
            this.TD_OVERALL_STATUS.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            // 
            // TD_BARCODE_SCAN_RESULT
            // 
            this.TD_BARCODE_SCAN_RESULT.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.TD_BARCODE_SCAN_RESULT.DataPropertyName = "TD_BARCODE_SCAN_RESULT";
            this.TD_BARCODE_SCAN_RESULT.HeaderText = "SCAN RESULT";
            this.TD_BARCODE_SCAN_RESULT.MinimumWidth = 100;
            this.TD_BARCODE_SCAN_RESULT.Name = "TD_BARCODE_SCAN_RESULT";
            this.TD_BARCODE_SCAN_RESULT.ReadOnly = true;
            this.TD_BARCODE_SCAN_RESULT.SortMode = System.Windows.Forms.DataGridViewColumnSortMode.NotSortable;
            // 
            // DataConsole
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 13F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(1904, 1041);
            this.Controls.Add(this.splitContainer1);
            this.Icon = ((System.Drawing.Icon)(resources.GetObject("$this.Icon")));
            this.MaximizeBox = false;
            this.MaximumSize = new System.Drawing.Size(1920, 1080);
            this.MinimizeBox = false;
            this.MinimumSize = new System.Drawing.Size(1918, 1030);
            this.Name = "DataConsole";
            this.SizeGripStyle = System.Windows.Forms.SizeGripStyle.Hide;
            this.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
            this.Text = "DATA CONSOLE";
            this.Load += new System.EventHandler(this.DataConsole_Load);
            this.splitContainer1.Panel1.ResumeLayout(false);
            this.splitContainer1.Panel2.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.splitContainer1)).EndInit();
            this.splitContainer1.ResumeLayout(false);
            this.panel1.ResumeLayout(false);
            this.archiveDataGroupBox.ResumeLayout(false);
            this.searchCriteriaGroupBox.ResumeLayout(false);
            this.panel11.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox5)).EndInit();
            this.statusStrip1.ResumeLayout(false);
            this.statusStrip1.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.dgv_Report)).EndInit();
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.SplitContainer splitContainer1;
        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.Button btn_Search;
        private System.Windows.Forms.Button btn_ExportToExcel;
        private System.Windows.Forms.ComboBox cb_PartStatus;
        private System.Windows.Forms.ComboBox cb_Result;
        private System.Windows.Forms.ComboBox cb_PartNumber;
        private System.Windows.Forms.Label lbl_Result;
        private System.Windows.Forms.Label lbl_PartStatus;
        private System.Windows.Forms.DateTimePicker dateTimePicker_EndDate;
        private System.Windows.Forms.Label lbl_EndDate;
        private System.Windows.Forms.DateTimePicker dateTimePicker_StartDate;
        private System.Windows.Forms.Label lbl_StartDate;
        private System.Windows.Forms.Label lbl_PartNumber;
        private System.Windows.Forms.Panel panel11;
        private System.Windows.Forms.PictureBox pictureBox5;
        private System.Windows.Forms.Label lbl_MacID;
        private System.Windows.Forms.Label label7;
        private System.Windows.Forms.DataGridView dgv_Report;
        private System.Windows.Forms.StatusStrip statusStrip1;
        private System.Windows.Forms.ToolStripStatusLabel toolStripStatusLabel1;
        private System.Windows.Forms.GroupBox searchCriteriaGroupBox;
        private System.Windows.Forms.GroupBox archiveDataGroupBox;
        private System.Windows.Forms.Label label1;
        private System.Windows.Forms.Label label2;
        private System.Windows.Forms.Button btnArchive;
        private System.Windows.Forms.Label label3;
        private System.Windows.Forms.ComboBox cmbRetentionDays;
        private System.Windows.Forms.Label label4;
        private System.Windows.Forms.Label label5;
        private System.Windows.Forms.Label lblCutoffDate;
        private System.Windows.Forms.Label lblOldestRecordDate;
        private System.Windows.Forms.Label lblArchiveRecords;
        private System.Windows.Forms.Label lblTotalRecords;
        private System.Windows.Forms.ToolTip toolTip1;
        private System.Windows.Forms.Label label6;
        private System.Windows.Forms.DataGridViewTextBoxColumn SlNo;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_MACHINE_ID;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_EMPLOYEE_CODE;
        private System.Windows.Forms.DataGridViewTextBoxColumn MM_PART_NUMBER;
        private System.Windows.Forms.DataGridViewTextBoxColumn MM_ALC_CODE;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_LOT_NUMBER;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_TRACEABILITY_CODE;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_RECORD_DATE;
        private System.Windows.Forms.DataGridViewTextBoxColumn L1;
        private System.Windows.Forms.DataGridViewTextBoxColumn L2;
        private System.Windows.Forms.DataGridViewTextBoxColumn L3;
        private System.Windows.Forms.DataGridViewTextBoxColumn L4;
        private System.Windows.Forms.DataGridViewTextBoxColumn P1;
        private System.Windows.Forms.DataGridViewTextBoxColumn P2;
        private System.Windows.Forms.DataGridViewTextBoxColumn P3;
        private System.Windows.Forms.DataGridViewTextBoxColumn P4;
        private System.Windows.Forms.DataGridViewTextBoxColumn CAM1;
        private System.Windows.Forms.DataGridViewTextBoxColumn CAM2;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_OVERALL_STATUS;
        private System.Windows.Forms.DataGridViewTextBoxColumn TD_BARCODE_SCAN_RESULT;
    }
}