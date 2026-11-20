using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;

namespace EOLTester
{
    internal class LotLabelPrinter
    {
        private readonly string _printerName;
        private readonly string _prnBasePath;
        private readonly Dictionary<string, string> _templateCache;

        public LotLabelPrinter(string printerName, string prnBasePath)
        {
            if (string.IsNullOrWhiteSpace(printerName))
                throw new ArgumentException("Printer name is required.", nameof(printerName));
            if (string.IsNullOrWhiteSpace(prnBasePath))
                throw new ArgumentException("PRN base path is required.", nameof(prnBasePath));

            _printerName = printerName;
            _prnBasePath = prnBasePath;
            _templateCache = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
        }

        /// <summary>
        /// Print a lot label using the specified record and .prn file name.
        /// The record must already contain the correct LabelPrintTime to appear on the label.
        /// </summary>
        public void Print(LotLabelRecord record, string prnFileName)
        {
            if (record == null)
                throw new ArgumentNullException(nameof(record));
            if (string.IsNullOrWhiteSpace(prnFileName))
                throw new ArgumentException("PRN file name is required.", nameof(prnFileName));

            string template = LoadTemplate(prnFileName);
            string prnText = BuildPrnText(template, record);

            string tmpFile = Path.Combine(Path.GetTempPath(), "LOT_" + Guid.NewGuid().ToString("N") + ".prn");
            File.WriteAllText(tmpFile, prnText);

            Common.RawPrinterHelper.SendFileToPrinter(_printerName, tmpFile);
        }

        // ----------------- internal helpers -----------------

        private string LoadTemplate(string prnFileName)
        {
            string key = prnFileName.Trim();

            string cached;
            if (_templateCache.TryGetValue(key, out cached))
                return cached;

            string fullPath = Path.Combine(_prnBasePath, prnFileName);

            if (!File.Exists(fullPath))
                throw new FileNotFoundException("PRN template file not found.", fullPath);

            string content = File.ReadAllText(fullPath);
            if (string.IsNullOrWhiteSpace(content))
                throw new InvalidOperationException("PRN template file is empty: " + fullPath);

            _templateCache[key] = content;
            return content;
        }

        /// <summary>
        /// Replace placeholders in the template using LotLabelRecord.
        /// Expected placeholders in the .prn file:
        ///   @PartNumber@
        ///   @LotSerial@
        ///   @LotNumber@
        ///   @LotSize@
        ///   @StartTrace@
        ///   @EndTrace@
        ///   @WorkDate@   (ddMMyy)
        ///   @PrintTime@  (e.g. 03:15:22 PM)
        ///   @ModelName@
        ///   @EmployeeCode@
        /// </summary>
        private string BuildPrnText(string template, LotLabelRecord r)
        {
            string s = template ?? string.Empty;

            s = s.Replace("@PartNumber@", r.PartNumber ?? string.Empty);
            s = s.Replace("@LotSerial@", r.LotLabelSerial ?? string.Empty);
            s = s.Replace("@LotNumber@", r.LotLabelNumber.ToString(CultureInfo.InvariantCulture));
            s = s.Replace("@LotSize@", r.LotSize.ToString(CultureInfo.InvariantCulture));
            s = s.Replace("@StartTrace@", r.StartTraceCode ?? string.Empty);
            s = s.Replace("@EndTrace@", r.EndTraceCode ?? string.Empty);
            s = s.Replace("@ModelName@", r.ModelName ?? string.Empty);
            s = s.Replace("@EmployeeCode@", r.EmployeeCode ?? string.Empty);

            // WorkDate from record
            s = s.Replace("@WorkDate@", r.WorkDate.ToString("ddMMyy", CultureInfo.InvariantCulture));

            // PrintTime must already be in 12-hour format with AM/PM, stored in LabelPrintTime
            s = s.Replace("@PrintTime@", r.LabelPrintTime ?? string.Empty);

            return s;
        }
    }
}
