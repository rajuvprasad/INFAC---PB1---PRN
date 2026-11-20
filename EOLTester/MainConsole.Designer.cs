namespace EOLTester
{
    partial class MainConsole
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
            System.ComponentModel.ComponentResourceManager resources = new System.ComponentModel.ComponentResourceManager(typeof(MainConsole));
            this.panel1 = new System.Windows.Forms.Panel();
            this.toolStrip1 = new System.Windows.Forms.ToolStrip();
            this.toolStripBtn_Exit = new System.Windows.Forms.ToolStripButton();
            this.toolStripDropDownButton1 = new System.Windows.Forms.ToolStripDropDownButton();
            this.userManualToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
            this.supportToolStripMenuItem = new System.Windows.Forms.ToolStripMenuItem();
            this.toolStripBtn_Admin = new System.Windows.Forms.ToolStripButton();
            this.toolStripBtn_WorkData = new System.Windows.Forms.ToolStripButton();
            this.toolStripBtn_Test = new System.Windows.Forms.ToolStripButton();
            this.toolStripBtn_Settings = new System.Windows.Forms.ToolStripButton();
            this.toolStripBtn_COMPortSettings = new System.Windows.Forms.ToolStripButton();
            this.pictureBox1 = new System.Windows.Forms.PictureBox();
            this.toolStripButton_LotLabels = new System.Windows.Forms.ToolStripButton();
            this.panel1.SuspendLayout();
            this.toolStrip1.SuspendLayout();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).BeginInit();
            this.SuspendLayout();
            // 
            // panel1
            // 
            this.panel1.Controls.Add(this.toolStrip1);
            this.panel1.Controls.Add(this.pictureBox1);
            this.panel1.Dock = System.Windows.Forms.DockStyle.Fill;
            this.panel1.Location = new System.Drawing.Point(0, 0);
            this.panel1.Name = "panel1";
            this.panel1.Size = new System.Drawing.Size(1350, 699);
            this.panel1.TabIndex = 0;
            // 
            // toolStrip1
            // 
            this.toolStrip1.BackColor = System.Drawing.Color.White;
            this.toolStrip1.Items.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.toolStripBtn_Exit,
            this.toolStripDropDownButton1,
            this.toolStripBtn_Admin,
            this.toolStripBtn_WorkData,
            this.toolStripBtn_Test,
            this.toolStripBtn_Settings,
            this.toolStripBtn_COMPortSettings,
            this.toolStripButton_LotLabels});
            this.toolStrip1.Location = new System.Drawing.Point(0, 0);
            this.toolStrip1.Name = "toolStrip1";
            this.toolStrip1.RightToLeft = System.Windows.Forms.RightToLeft.Yes;
            this.toolStrip1.Size = new System.Drawing.Size(1350, 48);
            this.toolStrip1.TabIndex = 3;
            this.toolStrip1.Text = "toolStrip1";
            // 
            // toolStripBtn_Exit
            // 
            this.toolStripBtn_Exit.AutoSize = false;
            this.toolStripBtn_Exit.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_Exit.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_Exit.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_Exit.Image")));
            this.toolStripBtn_Exit.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_Exit.Name = "toolStripBtn_Exit";
            this.toolStripBtn_Exit.Size = new System.Drawing.Size(90, 45);
            this.toolStripBtn_Exit.Text = "EXIT";
            this.toolStripBtn_Exit.Click += new System.EventHandler(this.toolStripBtn_Exit_Click);
            // 
            // toolStripDropDownButton1
            // 
            this.toolStripDropDownButton1.AutoSize = false;
            this.toolStripDropDownButton1.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripDropDownButton1.DropDownItems.AddRange(new System.Windows.Forms.ToolStripItem[] {
            this.userManualToolStripMenuItem,
            this.supportToolStripMenuItem});
            this.toolStripDropDownButton1.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripDropDownButton1.Image = ((System.Drawing.Image)(resources.GetObject("toolStripDropDownButton1.Image")));
            this.toolStripDropDownButton1.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripDropDownButton1.Name = "toolStripDropDownButton1";
            this.toolStripDropDownButton1.RightToLeft = System.Windows.Forms.RightToLeft.No;
            this.toolStripDropDownButton1.Size = new System.Drawing.Size(90, 45);
            this.toolStripDropDownButton1.Text = "HELP";
            // 
            // userManualToolStripMenuItem
            // 
            this.userManualToolStripMenuItem.Name = "userManualToolStripMenuItem";
            this.userManualToolStripMenuItem.ShortcutKeys = ((System.Windows.Forms.Keys)(((System.Windows.Forms.Keys.Control | System.Windows.Forms.Keys.Shift) 
            | System.Windows.Forms.Keys.M)));
            this.userManualToolStripMenuItem.Size = new System.Drawing.Size(216, 22);
            this.userManualToolStripMenuItem.Text = "User Manual";
            this.userManualToolStripMenuItem.Click += new System.EventHandler(this.userManualToolStripMenuItem_Click);
            // 
            // supportToolStripMenuItem
            // 
            this.supportToolStripMenuItem.Name = "supportToolStripMenuItem";
            this.supportToolStripMenuItem.ShortcutKeys = ((System.Windows.Forms.Keys)(((System.Windows.Forms.Keys.Control | System.Windows.Forms.Keys.Shift) 
            | System.Windows.Forms.Keys.S)));
            this.supportToolStripMenuItem.Size = new System.Drawing.Size(216, 22);
            this.supportToolStripMenuItem.Text = "Support Info";
            this.supportToolStripMenuItem.Click += new System.EventHandler(this.supportToolStripMenuItem_Click);
            // 
            // toolStripBtn_Admin
            // 
            this.toolStripBtn_Admin.AutoSize = false;
            this.toolStripBtn_Admin.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_Admin.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_Admin.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_Admin.Image")));
            this.toolStripBtn_Admin.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_Admin.Name = "toolStripBtn_Admin";
            this.toolStripBtn_Admin.Size = new System.Drawing.Size(90, 45);
            this.toolStripBtn_Admin.Text = "ADMIN";
            this.toolStripBtn_Admin.Click += new System.EventHandler(this.toolStripBtn_Admin_Click);
            // 
            // toolStripBtn_WorkData
            // 
            this.toolStripBtn_WorkData.AutoSize = false;
            this.toolStripBtn_WorkData.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_WorkData.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_WorkData.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_WorkData.Image")));
            this.toolStripBtn_WorkData.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_WorkData.Margin = new System.Windows.Forms.Padding(0, 1, 2, 2);
            this.toolStripBtn_WorkData.Name = "toolStripBtn_WorkData";
            this.toolStripBtn_WorkData.Size = new System.Drawing.Size(90, 45);
            this.toolStripBtn_WorkData.Text = "WORK DATA";
            this.toolStripBtn_WorkData.Click += new System.EventHandler(this.toolStripBtn_WorkData_Click);
            // 
            // toolStripBtn_Test
            // 
            this.toolStripBtn_Test.AutoSize = false;
            this.toolStripBtn_Test.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_Test.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_Test.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_Test.Image")));
            this.toolStripBtn_Test.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_Test.Margin = new System.Windows.Forms.Padding(0, 1, 2, 2);
            this.toolStripBtn_Test.Name = "toolStripBtn_Test";
            this.toolStripBtn_Test.Size = new System.Drawing.Size(90, 45);
            this.toolStripBtn_Test.Text = "TEST";
            this.toolStripBtn_Test.Click += new System.EventHandler(this.toolStripBtn_Test_Click);
            // 
            // toolStripBtn_Settings
            // 
            this.toolStripBtn_Settings.AutoSize = false;
            this.toolStripBtn_Settings.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_Settings.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_Settings.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_Settings.Image")));
            this.toolStripBtn_Settings.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_Settings.Margin = new System.Windows.Forms.Padding(0, 1, 2, 2);
            this.toolStripBtn_Settings.Name = "toolStripBtn_Settings";
            this.toolStripBtn_Settings.Size = new System.Drawing.Size(110, 45);
            this.toolStripBtn_Settings.Text = "MODEL SETTINGS";
            this.toolStripBtn_Settings.Click += new System.EventHandler(this.toolStripBtn_Settings_Click);
            // 
            // toolStripBtn_COMPortSettings
            // 
            this.toolStripBtn_COMPortSettings.AutoSize = false;
            this.toolStripBtn_COMPortSettings.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripBtn_COMPortSettings.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold, System.Drawing.GraphicsUnit.Point, ((byte)(0)));
            this.toolStripBtn_COMPortSettings.Image = ((System.Drawing.Image)(resources.GetObject("toolStripBtn_COMPortSettings.Image")));
            this.toolStripBtn_COMPortSettings.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripBtn_COMPortSettings.Margin = new System.Windows.Forms.Padding(0, 1, 2, 2);
            this.toolStripBtn_COMPortSettings.Name = "toolStripBtn_COMPortSettings";
            this.toolStripBtn_COMPortSettings.Size = new System.Drawing.Size(110, 45);
            this.toolStripBtn_COMPortSettings.Text = "PORT SETTINGS";
            this.toolStripBtn_COMPortSettings.Click += new System.EventHandler(this.toolStripBtn_COMPortSettings_Click);
            // 
            // pictureBox1
            // 
            this.pictureBox1.Dock = System.Windows.Forms.DockStyle.Bottom;
            this.pictureBox1.Image = global::EOLTester.Properties.Resources.welcome_image;
            this.pictureBox1.Location = new System.Drawing.Point(0, 49);
            this.pictureBox1.Name = "pictureBox1";
            this.pictureBox1.Size = new System.Drawing.Size(1350, 650);
            this.pictureBox1.SizeMode = System.Windows.Forms.PictureBoxSizeMode.StretchImage;
            this.pictureBox1.TabIndex = 2;
            this.pictureBox1.TabStop = false;
            // 
            // toolStripButton_LotLabels
            // 
            this.toolStripButton_LotLabels.AutoSize = false;
            this.toolStripButton_LotLabels.DisplayStyle = System.Windows.Forms.ToolStripItemDisplayStyle.Text;
            this.toolStripButton_LotLabels.Font = new System.Drawing.Font("Calibri", 9.75F, System.Drawing.FontStyle.Bold);
            this.toolStripButton_LotLabels.Image = ((System.Drawing.Image)(resources.GetObject("toolStripButton_LotLabels.Image")));
            this.toolStripButton_LotLabels.ImageTransparentColor = System.Drawing.Color.Magenta;
            this.toolStripButton_LotLabels.Margin = new System.Windows.Forms.Padding(0, 1, 2, 2);
            this.toolStripButton_LotLabels.Name = "toolStripButton_LotLabels";
            this.toolStripButton_LotLabels.Size = new System.Drawing.Size(90, 45);
            this.toolStripButton_LotLabels.Text = "LOT LABELS";
            this.toolStripButton_LotLabels.Click += new System.EventHandler(this.toolStripButton_LotLabels_Click);
            // 
            // MainConsole
            // 
            this.AutoScaleDimensions = new System.Drawing.SizeF(6F, 13F);
            this.AutoScaleMode = System.Windows.Forms.AutoScaleMode.Font;
            this.ClientSize = new System.Drawing.Size(1350, 699);
            this.Controls.Add(this.panel1);
            this.Icon = ((System.Drawing.Icon)(resources.GetObject("$this.Icon")));
            this.MaximizeBox = false;
            this.MaximumSize = new System.Drawing.Size(1366, 738);
            this.MinimizeBox = false;
            this.MinimumSize = new System.Drawing.Size(1366, 738);
            this.Name = "MainConsole";
            this.SizeGripStyle = System.Windows.Forms.SizeGripStyle.Hide;
            this.StartPosition = System.Windows.Forms.FormStartPosition.CenterScreen;
            this.Text = "EOL Main Console";
            this.FormClosed += new System.Windows.Forms.FormClosedEventHandler(this.MainConsole_FormClosed);
            this.Load += new System.EventHandler(this.MainConsole_Load);
            this.panel1.ResumeLayout(false);
            this.panel1.PerformLayout();
            this.toolStrip1.ResumeLayout(false);
            this.toolStrip1.PerformLayout();
            ((System.ComponentModel.ISupportInitialize)(this.pictureBox1)).EndInit();
            this.ResumeLayout(false);

        }

        #endregion

        private System.Windows.Forms.Panel panel1;
        private System.Windows.Forms.PictureBox pictureBox1;
        private System.Windows.Forms.ToolStrip toolStrip1;
        private System.Windows.Forms.ToolStripButton toolStripBtn_Exit;
        private System.Windows.Forms.ToolStripDropDownButton toolStripDropDownButton1;
        private System.Windows.Forms.ToolStripMenuItem userManualToolStripMenuItem;
        private System.Windows.Forms.ToolStripMenuItem supportToolStripMenuItem;
        private System.Windows.Forms.ToolStripButton toolStripBtn_Admin;
        private System.Windows.Forms.ToolStripButton toolStripBtn_WorkData;
        private System.Windows.Forms.ToolStripButton toolStripBtn_Test;
        private System.Windows.Forms.ToolStripButton toolStripBtn_Settings;
        private System.Windows.Forms.ToolStripButton toolStripBtn_COMPortSettings;
        private System.Windows.Forms.ToolStripButton toolStripButton_LotLabels;
    }
}