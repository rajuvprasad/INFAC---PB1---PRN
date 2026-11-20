using System;

namespace EOLTester
{
    internal class LotLabelRecord
    {
        public string PartNumber { get; set; }
        public DateTime WorkDate { get; set; }
        public int LotLabelNumber { get; set; }
        public string LotLabelSerial { get; set; }
        public int LotSize { get; set; }
        public string StartTraceCode { get; set; }
        public string EndTraceCode { get; set; }
        public string EmployeeCode { get; set; }
        public bool IsPrinted { get; set; }
        public string LabelPrintTime { get; set; }
        public string ModelName { get; set; }
    }
}
