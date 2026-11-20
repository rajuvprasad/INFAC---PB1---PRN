using System;
using System.Collections.Generic;
using System.Data.OleDb;
using System.Globalization;

namespace EOLTester
{
    internal class LotLabelService
    {
        private readonly string _connectionString;
        private readonly LotLabelPrinter _printer;

        private string _partNumber;
        private string _modelName;
        private DateTime _workDate;
        private int _lotSize;
        private string _employeeCode;
        private string _prnFileName;            // just the file name from the form

        private int _currentLotLabelNumber;       // 1,2,3,...
        private int _okCountInCurrentLot;         // 0..lotSize
        private string _currentLotStartTraceCode; // first OK in lot
        private string _lastOkTraceCode;          // last OK seen
        private int _totalOkForDay;             // total OK for Part for Day

        public LotLabelService(string connectionString, LotLabelPrinter printer)
        {
            _connectionString = connectionString ?? throw new ArgumentException("Connection string is required.", nameof(connectionString));
            _printer = printer ?? throw new ArgumentNullException(nameof(printer));
        }

        // --------- Properties for UI (Current Lot Progress group box) ---------
        public int CurrentLotLabelNumber { get { return _currentLotLabelNumber; } }
        public int OkCountInCurrentLot { get { return _okCountInCurrentLot; } }
        public int LotSize { get { return _lotSize; } }
        public string CurrentLotStartTraceCode { get { return _currentLotStartTraceCode; } }
        public string LastOkTraceCode { get { return _lastOkTraceCode; } }
        public int TotalOkForDay { get { return _totalOkForDay; } }

        /// <summary>
        /// Initialize lot tracking for a given part and day.
        /// Call this when operator loads a part for today (and on app restart for that part).
        /// This performs the crash/restart recovery logic and sets internal state.
        /// </summary>
        public void InitForPartDay(string partNumber, DateTime workDate, int lotSize, string employeeCode, string prnFileName, string modelName)
        {
            if (string.IsNullOrWhiteSpace(partNumber)) throw new ArgumentException(nameof(partNumber));
            if (string.IsNullOrWhiteSpace(modelName)) throw new ArgumentException(nameof(modelName));
            if (lotSize <= 0) throw new ArgumentOutOfRangeException(nameof(lotSize));
            if (string.IsNullOrWhiteSpace(prnFileName)) throw new ArgumentException(nameof(prnFileName));

            _partNumber = partNumber;
            _modelName = modelName;
            _workDate = workDate.Date;
            _lotSize = lotSize;
            _employeeCode = employeeCode;
            _prnFileName = prnFileName;

            // 1) Next lot label number
            int lastLotNumber = GetLastLotNumber();
            _currentLotLabelNumber = lastLotNumber + 1;

            // 2) OK counts
            int totalOkTested = GetTotalOkTested();
            _totalOkForDay = totalOkTested;

            int totalOkInLots = GetTotalOkInLots();
            int leftoverOk = totalOkTested - totalOkInLots;
            if (leftoverOk < 0) leftoverOk = 0; // defensive

            if (leftoverOk == 0)
            {
                ResetCurrentLotState();
                return;
            }

            if (leftoverOk > _lotSize)
            {
                // This should not happen with your "print immediately when full" rule.
                // Log/alert as needed.
                leftoverOk = _lotSize; // clamp to avoid crash
            }

            // 3) Get ordered OK trace codes
            List<string> okCodes = GetOkTraceCodes();
            int consumedOk = totalOkInLots;

            // Exactly one full lot missing -> reconstruct and print it now
            if (leftoverOk == _lotSize)
            {
                string startTrace = okCodes[consumedOk];
                string endTrace = okCodes[consumedOk + _lotSize - 1];

                InsertAndPrintLot(startTrace, endTrace, _lotSize);
                _currentLotLabelNumber++;  // next lot number
                ResetCurrentLotState();     // nothing pending now
                return;
            }

            // leftoverOk in [1..lotSize-1] => one partial lot
            _currentLotStartTraceCode = okCodes[consumedOk];
            _lastOkTraceCode = okCodes[consumedOk + leftoverOk - 1];
            _okCountInCurrentLot = leftoverOk;
            // _currentLotLabelNumber stays as lastLotNumber + 1
        }

        /// <summary>
        /// Call this after each OK cable is tested for the currently loaded part/day.
        /// traceCode is the TRACEABILITY_CODE (string).
        /// </summary>
        public void OnCableOk(string traceCode)
        {
            if (string.IsNullOrEmpty(_partNumber))
                throw new InvalidOperationException("InitForPartDay must be called before OnCableOk.");

            _totalOkForDay++;

            if (_okCountInCurrentLot == 0)
            {
                _currentLotStartTraceCode = traceCode;
                _lastOkTraceCode = traceCode;
                _okCountInCurrentLot = 1;
            }
            else
            {
                _lastOkTraceCode = traceCode;
                _okCountInCurrentLot++;
            }

            if (_okCountInCurrentLot == _lotSize)
            {
                // Full lot ready
                InsertAndPrintLot(_currentLotStartTraceCode, _lastOkTraceCode, _lotSize);
                _currentLotLabelNumber++;
                ResetCurrentLotState();
            }
        }

        /// <summary>
        /// Call this in FormClosing when operator closes the test console for this part/day.
        /// If a partial lot exists, it prints and records it.
        /// </summary>
        public void OnOperatorClose()
        {
            if (_okCountInCurrentLot > 0 && _okCountInCurrentLot < _lotSize)
            {
                // Partial lot at close
                InsertAndPrintLot(_currentLotStartTraceCode, _lastOkTraceCode, _okCountInCurrentLot);
                _currentLotLabelNumber++;
            }

            ResetCurrentLotState();
        }

        // ----------------- Private helpers -----------------

        private void ResetCurrentLotState()
        {
            _okCountInCurrentLot = 0;
            _currentLotStartTraceCode = null;
            _lastOkTraceCode = null;
        }

        private void InsertAndPrintLot(string startTrace, string endTrace, int lotSize)
        {
            var rec = new LotLabelRecord
            {
                PartNumber = _partNumber,
                ModelName = _modelName,
                WorkDate = _workDate,
                LotLabelNumber = _currentLotLabelNumber,
                LotLabelSerial = $"{_workDate:yyyyMMdd}{_currentLotLabelNumber:0000}",
                LotSize = lotSize,
                StartTraceCode = startTrace,
                EndTraceCode = endTrace,
                EmployeeCode = _employeeCode,
                IsPrinted = true
            };

            // The time we want on the label and in DB (12-hour format with AM/PM)
            rec.LabelPrintTime = DateTime.Now.ToString("hh:mm:ss tt", CultureInfo.InvariantCulture);

            // Print via shared engine
            _printer.Print(rec, _prnFileName);

            // Persist this lot in TBL_PRODUCTION_LOT_LABELS
            InsertLotRow(rec);
        }

        private void InsertLotRow(LotLabelRecord rec)
        {
            const string sql = @"
            INSERT INTO TBL_PRODUCTION_LOT_LABELS
            (
                PART_NUMBER,
                WORK_DATE,
                LOT_LABEL_SERIAL,
                LOT_LABEL_NUMBER,
                LOT_SIZE,
                STARTING_TRACEABILITY_CODE,
                ENDING_TRACEABILITY_CODE,
                EMPLOYEE_CODE,
                IS_PRINTED,
                LABEL_PRINT_TIME,
                MODEL_NAME
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)";

            using var conn = new OleDbConnection(_connectionString);
            using var cmd = new OleDbCommand(sql, conn);

            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.PartNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = rec.WorkDate });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.LotLabelSerial });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Integer) { Value = rec.LotLabelNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Integer) { Value = rec.LotSize });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.StartTraceCode });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.EndTraceCode });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.EmployeeCode });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Boolean) { Value = rec.IsPrinted });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.LabelPrintTime });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = rec.ModelName });

            conn.Open();
            cmd.ExecuteNonQuery();
        }

        private int GetLastLotNumber()
        {
            const string sql = @"
            SELECT TOP 1 LOT_LABEL_NUMBER
            FROM TBL_PRODUCTION_LOT_LABELS
            WHERE PART_NUMBER = ? AND WORK_DATE = ?
            ORDER BY LOT_LABEL_NUMBER DESC";

            using var conn = new OleDbConnection(_connectionString);
            using var cmd = new OleDbCommand(sql, conn);
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = _partNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = _workDate });

            conn.Open();
            object result = cmd.ExecuteScalar();
            return (result == null || result == DBNull.Value) ? 0 : Convert.ToInt32(result);
        }

        private int GetTotalOkTested()
        {
            const string sql = @"
            SELECT COUNT(*)
            FROM TBL_TEST_DATA
            WHERE TD_PART_NUMBER = ?
              AND TD_RECORD_DATE = ?
              AND TD_OVERALL_STATUS = 'OK'";

            using var conn = new OleDbConnection(_connectionString);
            using var cmd = new OleDbCommand(sql, conn);
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = _partNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = _workDate });

            conn.Open();
            return Convert.ToInt32(cmd.ExecuteScalar());
        }

        private int GetTotalOkInLots()
        {
            const string sql = @"
            SELECT SUM(LOT_SIZE)
            FROM TBL_PRODUCTION_LOT_LABELS
            WHERE PART_NUMBER = ? AND WORK_DATE = ?";

            using var conn = new OleDbConnection(_connectionString);
            using var cmd = new OleDbCommand(sql, conn);
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = _partNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = _workDate });

            conn.Open();
            object result = cmd.ExecuteScalar();
            return (result == null || result == DBNull.Value) ? 0 : Convert.ToInt32(result);
        }

        private List<string> GetOkTraceCodes()
        {
            const string sql = @"
            SELECT TD_TRACEABILITY_CODE
            FROM TBL_TEST_DATA
            WHERE TD_PART_NUMBER = ?
              AND TD_RECORD_DATE = ?
              AND TD_OVERALL_STATUS = 'OK'
            ORDER BY ID";

            var list = new List<string>();

            using var conn = new OleDbConnection(_connectionString);
            using var cmd = new OleDbCommand(sql, conn);
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.VarChar) { Value = _partNumber });
            cmd.Parameters.Add(new OleDbParameter("?", OleDbType.Date) { Value = _workDate });

            conn.Open();
            using var reader = cmd.ExecuteReader();
            while (reader != null && reader.Read())
            {
                list.Add(reader["TD_TRACEABILITY_CODE"].ToString());
            }

            return list;
        }
    }
}
