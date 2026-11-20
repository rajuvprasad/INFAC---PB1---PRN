namespace EOLTester
{
    partial class LotLabelConsole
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
            System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle1 = new System.Windows.Forms.DataGridViewCellStyle();
            System.Windows.Forms.DataGridViewCellStyle dataGridViewCellStyle2 = new System.Windows.Forms.DataGridViewCellStyle();
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(LotLabelConsole));
            this.statusStrip1 = new System.Windows.Forms.StatusStrip();
            this.toolStripStatusLabel1 = new System.Windows.Forms.ToolStripStatusLabel();
            this.dgv_LotLabels = new System.Windows.Forms.DataGridView();
            this.panel11 = new System.Windows.Forms.Panel();
            this.pictureBox5 = new System.Windows.Forms.PictureBox();
            this.lbl_MacID = new System.Windows.Forms.Label();
            this.label7 = new System.Windows.Forms.Label();
            this.splitContainer1 = new System.Windows.Forms.SplitContainer();
            this.panel1 = new System.Windows.Forms.Panel();
            this.groupBox2 = new System.Windows.Forms.GroupBox();
            this.label4 = new System.Windows.Forms.Label();
            this.label3 = new System.Windows.Forms.Label();
            this.txt_LotSize = new System.Windows.Forms.TextBox();
            this.label2 = new System.Windows.Forms.Label();
            this.cb_PrnFileList = new System.Windows.Forms.ComboBox();
            this.btn_Save = new System.Windows.Forms.Button();
            this.label1 = new System.Windows.Forms.Label();
            this.cb_All_Parts = new System.Windows.Forms.ComboBox();
            this.groupBox1 = new System.Windows.Forms.GroupBox();
            this.lbl_PartNumber = new System.Windows.Forms.Label();
            this.btn_Print = new System.Windows.Forms.Button();
            this.lblDate = new System.Windows.Forms.Label();
            this.cb_PartNumber = new System.Windows.Forms.ComboBox();
            this.dateTimePicker_Date = new System.Windows.Forms.DateTimePicker();
            this.PART_NUMBER = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.MODEL_NAME = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.WORK_DATE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.LOT_LABEL_NUMBER = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.LOT_LABEL_SERIAL = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.LOT_SIZE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.STARTING_TRACEABILITY_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.ENDING_TRACEABILITY_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.IS_PRINTED = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.LABEL_PRINT_TIME = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.EMPLOYEE_CODE = new System.Windows.Forms.DataGridViewTextBoxColumn();
            this.statusStrip1.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.dgv_LotLabels)).BeginInit();
            this.panel11.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox5)).BeginInit();
            ((System.ComponentModel.ISupportInitialize)(this.splitContainer1)).BeginInit();
            this.splitContainer1.Panel1.SuspendLayout();
            this.splitContainer1.Panel2.SuspendLayout();
            this.splitContainer1.SuspendLayout();
            this.panel1.SuspendLayout();
            this.groupBox2.SuspendLayout();
            this.groupBox1.SuspendLayout();
            this.SuspendLayout();
            // 
            // statusStrip1
            // 
            this.statusStrip1.AutoSize = false;
            this.statusStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.toolStripStatusLabel1});
            this.statusStrip1.Location = new System.Drawing.Point(0, 623);
            this.statusStrip1.Name = "statusStrip1";
            this.statusStrip1.Size = new System.Drawing.Size(1584, 36);
            this.statusStrip1.SizingGrip = false;
            this.statusStrip1.TabIndex = 265;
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
            this.toolStripStatusLabel1.Size = new System.Drawing.Size(1569, 31);
            this.toolStripStatusLabel1.Spring = true;
            this.toolStripStatusLabel1.Text = "Powered By: IRACRAT TECHNOLOGIES. Contact: INFO@IRACRAT.COM, (+91) 99623 44614.  " +
    "";
            this.toolStripStatusLabel1.TextAlign = System.Drawing.ContentAlignment.MiddleRight;
            // 
            // dgv_LotLabels
            // 
            this.dgv_LotLabels.AllowUserToAddRows = false;
            this.dgv_LotLabels.AllowUserToDeleteRows = false;
            this.dgv_LotLabels.AllowUserToResizeColumns = false;
            this.dgv_LotLabels.AllowUserToResizeRows = false;
            this.dgv_LotLabels.AutoSizeColumnsMode = System.Windows.Forms.DataGridViewAutoSizeColumnsMode.Fill;
            this.dgv_LotLabels.BackgroundColor = System.Drawing.SystemColors.Window;
            this.dgv_LotLabels.BorderStyle = System.Windows.Forms.BorderStyle.None;
            this.dgv_LotLabels.CellBorderStyle = System.Windows.Forms.DataGridViewCellBorderStyle.Raised;
            dataGridViewCellStyle1.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleCenter;
            dataGridViewCellStyle1.BackColor = System.Drawing.Color.Black;
            dataGridViewCellStyle1.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            dataGridViewCellStyle1.ForeColor = System.Drawing.Color.White;
            dataGridViewCellStyle1.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
            this.dgv_LotLabels.ColumnHeadersDefaultCellStyle = dataGridViewCellStyle1;
            this.dgv_LotLabels.ColumnHeadersHeight = 30;
            this.dgv_LotLabels.ColumnHeadersHeightSizeMode = System.Windows.Forms.DataGridViewColumnHeadersHeightSizeMode.DisableResizing;
            this.dgv_LotLabels.Columns.AddRange(new System.Windows.Forms.DataGridViewColumn[] {
            this.PART_NUMBER,
            this.MODEL_NAME,
            this.WORK_DATE,
            this.LOT_LABEL_NUMBER,
            this.LOT_LABEL_SERIAL,
            this.LOT_SIZE,
            this.STARTING_TRACEABILITY_CODE,
            this.ENDING_TRACEABILITY_CODE,
            this.IS_PRINTED,
            this.LABEL_PRINT_TIME,
            this.EMPLOYEE_CODE});
            dataGridViewCellStyle2.Alignment = System.Windows.Forms.DataGridViewContentAlignment.MiddleCenter;
            dataGridViewCellStyle2.BackColor = System.Drawing.SystemColors.Window;
            dataGridViewCellStyle2.Font = new System.Drawing.Font("Cambria", 8.25F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            dataGridViewCellStyle2.ForeColor = System.Drawing.SystemColors.ControlText;
            dataGridViewCellStyle2.SelectionBackColor = System.Drawing.SystemColors.Highlight;
            dataGridViewCellStyle2.SelectionForeColor = System.Drawing.SystemColors.HighlightText;
            dataGridViewCellStyle2.WrapMode = System.Windows.Forms.DataGridViewTriState.False;
            this.dgv_LotLabels.DefaultCellStyle = dataGridViewCellStyle2;
            this.dgv_LotLabels.Dock = System.Windows.Forms.DockStyle.Top;
            this.dgv_LotLabels.EnableHeadersVisualStyles = false;
            this.dgv_LotLabels.GridColor = System.Drawing.Color.LightGray;
            this.dgv_LotLabels.Location = new System.Drawing.Point(0, 0);
            this.dgv_LotLabels.Margin = new System.Windows.Forms.Padding(5);
            this.dgv_LotLabels.MultiSelect = false;
            this.dgv_LotLabels.Name = "dgv_LotLabels";
            this.dgv_LotLabels.ReadOnly = true;
            this.dgv_LotLabels.RowHeadersVisible = false;
            this.dgv_LotLabels.RowHeadersWidthSizeMode = System.Windows.Forms.DataGridViewRowHeadersWidthSizeMode.AutoSizeToDisplayedHeaders;
            this.dgv_LotLabels.SelectionMode = System.Windows.Forms.DataGridViewSelectionMode.FullRowSelect;
            this.dgv_LotLabels.Size = new System.Drawing.Size(1584, 624);
            this.dgv_LotLabels.TabIndex = 1;
            this.dgv_LotLabels.TabStop = false;
            this.dgv_LotLabels.SelectionChanged += new System.EventHandler(this.dgv_LotLabels_SelectionChanged);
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
            this.panel11.Size = new System.Drawing.Size(1584, 57);
            this.panel11.TabIndex = 5;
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
            this.lbl_MacID.Location = new System.Drawing.Point(1475, 1);
            this.lbl_MacID.Name = "lbl_MacID";
            this.lbl_MacID.Size = new System.Drawing.Size(105, 53);
            this.lbl_MacID.TabIndex = 47;
            this.lbl_MacID.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // label7
            // 
            this.label7.BackColor = System.Drawing.Color.Transparent;
            this.label7.Font = new System.Drawing.Font("Cambria", 27.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label7.Location = new System.Drawing.Point(548, 2);
            this.label7.Name = "label7";
            this.label7.Size = new System.Drawing.Size(489, 53);
            this.label7.TabIndex = 47;
            this.label7.Text = "EOL (END OF LINE) TESTER";
            this.label7.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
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
            this.splitContainer1.Panel1.Controls.Add(this.panel11);
            this.splitContainer1.Panel1.Controls.Add(this.panel1);
            this.splitContainer1.Panel1MinSize = 150;
            // 
            // splitContainer1.Panel2
            // 
            this.splitContainer1.Panel2.Controls.Add(this.statusStrip1);
            this.splitContainer1.Panel2.Controls.Add(this.dgv_LotLabels);
            this.splitContainer1.Size = new System.Drawing.Size(1584, 861);
            this.splitContainer1.SplitterDistance = 200;
            this.splitContainer1.SplitterWidth = 2;
            this.splitContainer1.TabIndex = 1;
            // 
            // panel1
            // 
            this.panel1.BackColor = System.Drawing.Color.White;
            this.panel1.Controls.Add(this.groupBox2);
            this.panel1.Controls.Add(this.groupBox1);
            this.panel1.Dock = System.Windows.Forms.DockStyle.Bottom;
            this.panel1.Location = new System.Drawing.Point(0, 57);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(1584, 143);
            this.panel1.TabIndex = 4;
            // 
            // groupBox2
            // 
            this.groupBox2.Controls.Add(this.label4);
            this.groupBox2.Controls.Add(this.label3);
            this.groupBox2.Controls.Add(this.txt_LotSize);
            this.groupBox2.Controls.Add(this.label2);
            this.groupBox2.Controls.Add(this.cb_PrnFileList);
            this.groupBox2.Controls.Add(this.btn_Save);
            this.groupBox2.Controls.Add(this.label1);
            this.groupBox2.Controls.Add(this.cb_All_Parts);
            this.groupBox2.Font = new System.Drawing.Font("Microsoft Sans Serif", 12F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.groupBox2.Location = new System.Drawing.Point(3, 3);
            this.groupBox2.Name = "groupBox2";
            this.groupBox2.Size = new System.Drawing.Size(788, 140);
            this.groupBox2.TabIndex = 45;
            this.groupBox2.TabStop = false;
            this.groupBox2.Text = "LOT LABEL SETTINGS";
            // 
            // label4
            // 
            this.label4.AutoSize = true;
            this.label4.Font = new System.Drawing.Font("Microsoft Sans Serif", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label4.ForeColor = System.Drawing.Color.Red;
            this.label4.Location = new System.Drawing.Point(19, 117);
            this.label4.Name = "label4";
            this.label4.Size = new System.Drawing.Size(753, 16);
            this.label4.TabIndex = 50;
            this.label4.Text = "PLEASE NOTE: Make sure all PRN files (names listed in PRN FILE Combo Box) exist u" +
    "nder project directory.";
            // 
            // label3
            // 
            this.label3.AutoSize = true;
            this.label3.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label3.Location = new System.Drawing.Point(387, 75);
            this.label3.Name = "label3";
            this.label3.Size = new System.Drawing.Size(68, 15);
            this.label3.TabIndex = 49;
            this.label3.Text = "LOT SIZE :";
            this.label3.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // txt_LotSize
            // 
            this.txt_LotSize.Font = new System.Drawing.Font("Cambria", 12F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.txt_LotSize.Location = new System.Drawing.Point(461, 69);
            this.txt_LotSize.MaxLength = 3;
            this.txt_LotSize.Name = "txt_LotSize";
            this.txt_LotSize.Size = new System.Drawing.Size(103, 26);
            this.txt_LotSize.TabIndex = 48;
            this.txt_LotSize.TextAlign = System.Windows.Forms.HorizontalAlignment.Center;
            // 
            // label2
            // 
            this.label2.AutoSize = true;
            this.label2.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label2.Location = new System.Drawing.Point(385, 33);
            this.label2.Name = "label2";
            this.label2.Size = new System.Drawing.Size(70, 15);
            this.label2.TabIndex = 45;
            this.label2.Text = "PRN FILE :";
            this.label2.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // cb_PrnFileList
            // 
            this.cb_PrnFileList.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_PrnFileList.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_PrnFileList.FormattingEnabled = true;
            this.cb_PrnFileList.Location = new System.Drawing.Point(461, 30);
            this.cb_PrnFileList.Name = "cb_PrnFileList";
            this.cb_PrnFileList.Size = new System.Drawing.Size(214, 23);
            this.cb_PrnFileList.TabIndex = 46;
            // 
            // btn_Save
            // 
            this.btn_Save.Anchor = System.Windows.Forms.AnchorStyles.Right;
            this.btn_Save.BackColor = System.Drawing.SystemColors.Control;
            this.btn_Save.FlatAppearance.BorderSize = 0;
            this.btn_Save.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
            this.btn_Save.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.btn_Save.ForeColor = System.Drawing.SystemColors.ControlText;
            this.btn_Save.Image = global::EOLTester.Properties.Resources.save;
            this.btn_Save.Location = new System.Drawing.Point(714, 47);
            this.btn_Save.Margin = new System.Windows.Forms.Padding(0);
            this.btn_Save.Name = "btn_Save";
            this.btn_Save.Size = new System.Drawing.Size(32, 32);
            this.btn_Save.TabIndex = 44;
            this.btn_Save.TabStop = false;
            this.btn_Save.UseVisualStyleBackColor = false;
            this.btn_Save.Click += new System.EventHandler(this.btn_Save_Click);
            // 
            // label1
            // 
            this.label1.AutoSize = true;
            this.label1.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.label1.Location = new System.Drawing.Point(20, 52);
            this.label1.Name = "label1";
            this.label1.Size = new System.Drawing.Size(102, 15);
            this.label1.TabIndex = 38;
            this.label1.Text = "PART NUMBER :";
            this.label1.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // cb_All_Parts
            // 
            this.cb_All_Parts.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_All_Parts.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_All_Parts.FormattingEnabled = true;
            this.cb_All_Parts.Location = new System.Drawing.Point(128, 47);
            this.cb_All_Parts.Name = "cb_All_Parts";
            this.cb_All_Parts.Size = new System.Drawing.Size(214, 23);
            this.cb_All_Parts.TabIndex = 43;
            this.cb_All_Parts.SelectedIndexChanged += new System.EventHandler(this.cb_All_Parts_SelectedIndexChanged);
            // 
            // groupBox1
            // 
            this.groupBox1.Controls.Add(this.lbl_PartNumber);
            this.groupBox1.Controls.Add(this.btn_Print);
            this.groupBox1.Controls.Add(this.lblDate);
            this.groupBox1.Controls.Add(this.cb_PartNumber);
            this.groupBox1.Controls.Add(this.dateTimePicker_Date);
            this.groupBox1.Font = new System.Drawing.Font("Microsoft Sans Serif", 12F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.groupBox1.Location = new System.Drawing.Point(794, 3);
            this.groupBox1.Name = "groupBox1";
            this.groupBox1.Size = new System.Drawing.Size(790, 140);
            this.groupBox1.TabIndex = 44;
            this.groupBox1.TabStop = false;
            this.groupBox1.Text = "LOT LABELS SEARCH CRITERIA";
            // 
            // lbl_PartNumber
            // 
            this.lbl_PartNumber.AutoSize = true;
            this.lbl_PartNumber.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lbl_PartNumber.Location = new System.Drawing.Point(355, 69);
            this.lbl_PartNumber.Name = "lbl_PartNumber";
            this.lbl_PartNumber.Size = new System.Drawing.Size(102, 15);
            this.lbl_PartNumber.TabIndex = 38;
            this.lbl_PartNumber.Text = "PART NUMBER :";
            this.lbl_PartNumber.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // btn_Print
            // 
            this.btn_Print.BackColor = System.Drawing.SystemColors.Control;
            this.btn_Print.Enabled = false;
            this.btn_Print.FlatAppearance.BorderSize = 0;
            this.btn_Print.FlatStyle = System.Windows.Forms.FlatStyle.Flat;
            this.btn_Print.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.btn_Print.ForeColor = System.Drawing.SystemColors.ControlText;
            this.btn_Print.Image = global::EOLTester.Properties.Resources.print;
            this.btn_Print.Location = new System.Drawing.Point(711, 56);
            this.btn_Print.Margin = new System.Windows.Forms.Padding(0);
            this.btn_Print.Name = "btn_Print";
            this.btn_Print.Size = new System.Drawing.Size(40, 40);
            this.btn_Print.TabIndex = 35;
            this.btn_Print.UseVisualStyleBackColor = false;
            this.btn_Print.Click += new System.EventHandler(this.btn_Print_Click);
            // 
            // lblDate
            // 
            this.lblDate.AutoSize = true;
            this.lblDate.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.lblDate.Location = new System.Drawing.Point(38, 69);
            this.lblDate.Name = "lblDate";
            this.lblDate.Size = new System.Drawing.Size(46, 15);
            this.lblDate.TabIndex = 39;
            this.lblDate.Text = "DATE :";
            this.lblDate.TextAlign = System.Drawing.ContentAlignment.MiddleCenter;
            // 
            // cb_PartNumber
            // 
            this.cb_PartNumber.DropDownStyle = System.Windows.Forms.ComboBoxStyle.DropDownList;
            this.cb_PartNumber.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.cb_PartNumber.FormattingEnabled = true;
            this.cb_PartNumber.Location = new System.Drawing.Point(463, 63);
            this.cb_PartNumber.Name = "cb_PartNumber";
            this.cb_PartNumber.Size = new System.Drawing.Size(214, 23);
            this.cb_PartNumber.TabIndex = 43;
            this.cb_PartNumber.SelectedIndexChanged += new System.EventHandler(this.cb_PartNumber_SelectedIndexChanged);
            // 
            // dateTimePicker_Date
            // 
            this.dateTimePicker_Date.CalendarFont = new System.Drawing.Font("Cambria", 8.25F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_Date.Font = new System.Drawing.Font("Cambria", 9.75F, System.Drawing.FontStyle.Regular, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.dateTimePicker_Date.Location = new System.Drawing.Point(90, 63);
            this.dateTimePicker_Date.Name = "dateTimePicker_Date";
            this.dateTimePicker_Date.Size = new System.Drawing.Size(216, 23);
            this.dateTimePicker_Date.TabIndex = 37;
            this.dateTimePicker_Date.TabStop = false;
            this.dateTimePicker_Date.Value = new System.DateTime(2025, 11, 18, 0, 0, 0, 0);
            this.dateTimePicker_Date.ValueChanged += new System.EventHandler(this.dateTimePicker_Date_ValueChanged);
            // 
            // PART_NUMBER
            // 
            this.PART_NUMBER.DataPropertyName = "PART_NUMBER";
            this.PART_NUMBER.HeaderText = "PART_NUMBER";
            this.PART_NUMBER.Name = "PART_NUMBER";
            this.PART_NUMBER.ReadOnly = true;
            this.PART_NUMBER.Visible = false;
            // 
            // MODEL_NAME
            // 
            this.MODEL_NAME.DataPropertyName = "MODEL_NAME";
            this.MODEL_NAME.HeaderText = "MODEL_NAME";
            this.MODEL_NAME.Name = "MODEL_NAME";
            this.MODEL_NAME.ReadOnly = true;
            this.MODEL_NAME.Visible = false;
            // 
            // WORK_DATE
            // 
            this.WORK_DATE.DataPropertyName = "WORK_DATE";
            this.WORK_DATE.HeaderText = "WORK_DATE";
            this.WORK_DATE.Name = "WORK_DATE";
            this.WORK_DATE.ReadOnly = true;
            this.WORK_DATE.Visible = false;
            // 
            // LOT_LABEL_NUMBER
            // 
            this.LOT_LABEL_NUMBER.AutoSizeMode = System.Windows.Forms.DataGridViewAutoSizeColumnMode.None;
            this.LOT_LABEL_NUMBER.DataPropertyName = "LOT_LABEL_NUMBER";
            this.LOT_LABEL_NUMBER.HeaderText = "LABEL NUMBER";
            this.LOT_LABEL_NUMBER.MinimumWidth = 150;
            this.LOT_LABEL_NUMBER.Name = "LOT_LABEL_NUMBER";
            this.LOT_LABEL_NUMBER.ReadOnly = true;
            this.LOT_LABEL_NUMBER.Width = 150;
            // 
            // LOT_LABEL_SERIAL
            // 
            this.LOT_LABEL_SERIAL.DataPropertyName = "LOT_LABEL_SERIAL";
            this.LOT_LABEL_SERIAL.HeaderText = "LOT LABEL SERIAL";
            this.LOT_LABEL_SERIAL.MinimumWidth = 250;
            this.LOT_LABEL_SERIAL.Name = "LOT_LABEL_SERIAL";
            this.LOT_LABEL_SERIAL.ReadOnly = true;
            // 
            // LOT_SIZE
            // 
            this.LOT_SIZE.DataPropertyName = "LOT_SIZE";
            this.LOT_SIZE.HeaderText = "LOT SIZE";
            this.LOT_SIZE.MinimumWidth = 80;
            this.LOT_SIZE.Name = "LOT_SIZE";
            this.LOT_SIZE.ReadOnly = true;
            // 
            // STARTING_TRACEABILITY_CODE
            // 
            this.STARTING_TRACEABILITY_CODE.DataPropertyName = "STARTING_TRACEABILITY_CODE";
            this.STARTING_TRACEABILITY_CODE.HeaderText = "STARTING TRACEABILITY CODE";
            this.STARTING_TRACEABILITY_CODE.MinimumWidth = 250;
            this.STARTING_TRACEABILITY_CODE.Name = "STARTING_TRACEABILITY_CODE";
            this.STARTING_TRACEABILITY_CODE.ReadOnly = true;
            // 
            // ENDING_TRACEABILITY_CODE
            // 
            this.ENDING_TRACEABILITY_CODE.DataPropertyName = "ENDING_TRACEABILITY_CODE";
            this.ENDING_TRACEABILITY_CODE.HeaderText = "ENDING TRACEABILITY CODE";
            this.ENDING_TRACEABILITY_CODE.MinimumWidth = 250;
            this.ENDING_TRACEABILITY_CODE.Name = "ENDING_TRACEABILITY_CODE";
            this.ENDING_TRACEABILITY_CODE.ReadOnly = true;
            // 
            // IS_PRINTED
            // 
            this.IS_PRINTED.DataPropertyName = "IS_PRINTED";
            this.IS_PRINTED.HeaderText = "IS PRINTED";
            this.IS_PRINTED.MinimumWidth = 80;
            this.IS_PRINTED.Name = "IS_PRINTED";
            this.IS_PRINTED.ReadOnly = true;
            // 
            // LABEL_PRINT_TIME
            // 
            this.LABEL_PRINT_TIME.DataPropertyName = "LABEL_PRINT_TIME";
            this.LABEL_PRINT_TIME.HeaderText = "LABEL PRINT TIME";
            this.LABEL_PRINT_TIME.MinimumWidth = 150;
            this.LABEL_PRINT_TIME.Name = "LABEL_PRINT_TIME";
            this.LABEL_PRINT_TIME.ReadOnly = true;
            // 
            // EMPLOYEE_CODE
            // 
            this.EMPLOYEE_CODE.DataPropertyName = "EMPLOYEE_CODE";
            this.EMPLOYEE_CODE.HeaderText = "EMPLOYEE CODE";
            this.EMPLOYEE_CODE.MinimumWidth = 80;
            this.EMPLOYEE_CODE.Name = "EMPLOYEE_CODE";
            this.EMPLOYEE_CODE.ReadOnly = true;
            // 
            // LotLabelConsole
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 13F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(1584, 861);
            this.Controls.Add(this.splitContainer1);
            this.Icon = ((System.Drawing.Icon)(resources.GetObject("$this.Icon")));
            this.MaximizeBox = false;
            this.MaximumSize = new System.Drawing.Size(1600, 900);
            this.MinimizeBox = false;
            this.MinimumSize = new System.Drawing.Size(1600, 900);
            this.Name = "LotLabelConsole";
            this.SizeGripStyle = System.Windows.Forms.SizeGripStyle.Hide;
            this.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
            this.Text = "LOT LABEL CONSOLE";
            this.Load += new System.EventHandler(this.LotLabelConsole_Load);
            this.statusStrip1.ResumeLayout(false);
            this.statusStrip1.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.dgv_LotLabels)).EndInit();
            this.panel11.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox5)).EndInit();
            this.splitContainer1.Panel1.ResumeLayout(false);
            this.splitContainer1.Panel2.ResumeLayout(false);
            ((System.ComponentModel.ISupportInitialize)(this.splitContainer1)).EndInit();
            this.splitContainer1.ResumeLayout(false);
            this.panel1.ResumeLayout(false);
            this.groupBox2.ResumeLayout(false);
            this.groupBox2.PerformLayout();
            this.groupBox1.ResumeLayout(false);
            this.groupBox1.PerformLayout();
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.StatusStrip statusStrip1;
        private System.Windows.Forms.ToolStripStatusLabel toolStripStatusLabel1;
        private System.Windows.Forms.DataGridView dgv_LotLabels;
        private System.Windows.Forms.Panel panel11;
        private System.Windows.Forms.PictureBox pictureBox5;
        private System.Windows.Forms.Label lbl_MacID;
        private System.Windows.Forms.Label label7;
        private System.Windows.Forms.SplitContainer splitContainer1;
        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.Button btn_Print;
        private System.Windows.Forms.ComboBox cb_PartNumber;
        private System.Windows.Forms.DateTimePicker dateTimePicker_Date;
        private System.Windows.Forms.Label lblDate;
        private System.Windows.Forms.Label lbl_PartNumber;
        private System.Windows.Forms.GroupBox groupBox1;
        private System.Windows.Forms.GroupBox groupBox2;
        private System.Windows.Forms.Label label1;
        private System.Windows.Forms.ComboBox cb_All_Parts;
        private System.Windows.Forms.Button btn_Save;
        private System.Windows.Forms.Label label2;
        private System.Windows.Forms.ComboBox cb_PrnFileList;
        private System.Windows.Forms.Label label3;
        private System.Windows.Forms.TextBox txt_LotSize;
        private System.Windows.Forms.Label label4;
        private System.Windows.Forms.DataGridViewTextBoxColumn PART_NUMBER;
        private System.Windows.Forms.DataGridViewTextBoxColumn MODEL_NAME;
        private System.Windows.Forms.DataGridViewTextBoxColumn WORK_DATE;
        private System.Windows.Forms.DataGridViewTextBoxColumn LOT_LABEL_NUMBER;
        private System.Windows.Forms.DataGridViewTextBoxColumn LOT_LABEL_SERIAL;
        private System.Windows.Forms.DataGridViewTextBoxColumn LOT_SIZE;
        private System.Windows.Forms.DataGridViewTextBoxColumn STARTING_TRACEABILITY_CODE;
        private System.Windows.Forms.DataGridViewTextBoxColumn ENDING_TRACEABILITY_CODE;
        private System.Windows.Forms.DataGridViewTextBoxColumn IS_PRINTED;
        private System.Windows.Forms.DataGridViewTextBoxColumn LABEL_PRINT_TIME;
        private System.Windows.Forms.DataGridViewTextBoxColumn EMPLOYEE_CODE;
    }
}