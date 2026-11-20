using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading.Tasks;

namespace EOLTester.Common
{
    internal static class Constants
    {
        public const string machineID = "PB1";

        public const string dbConnectionString = @"Provider=Microsoft.ACE.OLEDB.12.0;Data Source=|DataDirectory|\eol.accdb;Jet OLEDB:Database Password=mypassword; OLE DB Services=-1";

        public const string tmpLabelPrintFileName = @"EOL_LABEL_PRNTR_FILE.prn";

        public const string printerName = "EOL_LABEL_PRNTR";

        public const string lotPrinterName = "LOT_LABEL_PRNTR";

        public const string logBookStartingEntryPrintFileName = @"EOL_LOG_BOOK_STARTING_ENTRY.prn";

        public const string logBookEndingEntryPrintFileName = @"EOL_LOG_BOOK_ENDING_ENTRY.prn";
    }
}
