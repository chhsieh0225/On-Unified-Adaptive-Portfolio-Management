#!/usr/bin/env python3
"""
Data Integrity Testing Suite
Tests for data correctness, consistency, and readiness for analysis
"""

import pandas as pd
import numpy as np
from pathlib import Path
import zipfile


class DataIntegrityTester:
    """Comprehensive data integrity testing"""

    def __init__(self):
        self.test_results = []
        self.passed = 0
        self.failed = 0

    def log_test(self, test_name, passed, message=""):
        """Log test result"""
        status = "✅ PASS" if passed else "❌ FAIL"
        self.test_results.append({
            'test': test_name,
            'status': status,
            'message': message
        })
        if passed:
            self.passed += 1
        else:
            self.failed += 1
        print(f"{status}: {test_name}")
        if message:
            print(f"   {message}")

    def test_file_existence(self):
        """Test that all required files exist"""
        print("\n" + "=" * 80)
        print("FILE EXISTENCE TESTS")
        print("=" * 80)

        files = [
            'bm_opp.csv',
            'investment.csv',
            'mktrf.csv',
            'sp500ccm.csv',
            'value_weighted_return.csv',
            'tic_quarter_marketcap.csv.zip'
        ]

        for filename in files:
            path = Path(filename)
            exists = path.exists()
            self.log_test(f"File exists: {filename}", exists)

        # Check directory
        tb_dir = Path('us_om_treasury_bill_rate')
        self.log_test("Directory exists: us_om_treasury_bill_rate", tb_dir.exists())

        if tb_dir.exists():
            tb_files = list(tb_dir.glob('*.csv'))
            self.log_test(
                "Treasury bill files (2010-2023)",
                len(tb_files) >= 14,
                f"Found {len(tb_files)} files"
            )

    def test_data_loading(self):
        """Test that all files can be loaded"""
        print("\n" + "=" * 80)
        print("DATA LOADING TESTS")
        print("=" * 80)

        # CSV files
        csv_files = {
            'bm_opp': 'bm_opp.csv',
            'investment': 'investment.csv',
            'mktrf': 'mktrf.csv',
            'sp500ccm': 'sp500ccm.csv',
            'value_weighted_return': 'value_weighted_return.csv'
        }

        self.data = {}

        for name, filename in csv_files.items():
            try:
                df = pd.read_csv(filename)
                self.data[name] = df
                self.log_test(
                    f"Load CSV: {name}",
                    True,
                    f"{len(df):,} rows loaded"
                )
            except Exception as e:
                self.log_test(f"Load CSV: {name}", False, str(e))

        # ZIP file
        try:
            with zipfile.ZipFile('tic_quarter_marketcap.csv.zip', 'r') as zip_ref:
                csv_filename = zip_ref.namelist()[0]
                with zip_ref.open(csv_filename) as f:
                    df = pd.read_csv(f)
                    self.data['tic_quarter_marketcap'] = df
                    self.log_test(
                        "Load ZIP: tic_quarter_marketcap",
                        True,
                        f"{len(df):,} rows loaded"
                    )
        except Exception as e:
            self.log_test("Load ZIP: tic_quarter_marketcap", False, str(e))

    def test_column_presence(self):
        """Test that required columns exist"""
        print("\n" + "=" * 80)
        print("COLUMN PRESENCE TESTS")
        print("=" * 80)

        required_columns = {
            'bm_opp': ['permno', 'qdate', 'bm', 'opmbd', 'TICKER'],
            'investment': ['gvkey', 'datadate', 'atq', 'tic'],
            'mktrf': ['Date', 'mktrf'],
            'sp500ccm': ['date', 'permno', 'ticker'],
            'value_weighted_return': ['caldt', 'vwretx'],
            'tic_quarter_marketcap': ['gvkey', 'datadate', 'tic', 'cshoc', 'prccd']
        }

        for dataset, cols in required_columns.items():
            if dataset in self.data:
                df = self.data[dataset]
                missing_cols = [col for col in cols if col not in df.columns]
                passed = len(missing_cols) == 0
                msg = "" if passed else f"Missing: {missing_cols}"
                self.log_test(f"Columns in {dataset}", passed, msg)

    def test_date_formats(self):
        """Test that dates can be parsed correctly"""
        print("\n" + "=" * 80)
        print("DATE FORMAT TESTS")
        print("=" * 80)

        date_fields = {
            'bm_opp': 'qdate',
            'mktrf': 'Date',
            'sp500ccm': 'date',
            'value_weighted_return': 'caldt',
            'tic_quarter_marketcap': 'datadate'
        }

        for dataset, date_col in date_fields.items():
            if dataset in self.data:
                df = self.data[dataset]
                if date_col in df.columns:
                    try:
                        dates = pd.to_datetime(df[date_col])
                        # Check for valid dates
                        valid_count = dates.notna().sum()
                        total_count = len(dates)
                        passed = valid_count > 0
                        msg = f"{valid_count}/{total_count} valid dates"
                        self.log_test(f"Date parsing: {dataset}.{date_col}", passed, msg)
                    except Exception as e:
                        self.log_test(f"Date parsing: {dataset}.{date_col}", False, str(e))

    def test_numeric_fields(self):
        """Test that numeric fields are valid"""
        print("\n" + "=" * 80)
        print("NUMERIC FIELD TESTS")
        print("=" * 80)

        numeric_fields = {
            'bm_opp': ['bm', 'opmbd'],
            'mktrf': ['mktrf'],
            'value_weighted_return': ['vwretx'],
            'tic_quarter_marketcap': ['cshoc', 'prccd']
        }

        for dataset, fields in numeric_fields.items():
            if dataset in self.data:
                df = self.data[dataset]
                for field in fields:
                    if field in df.columns:
                        try:
                            # Check if can convert to numeric
                            numeric = pd.to_numeric(df[field], errors='coerce')
                            non_null_count = numeric.notna().sum()
                            inf_count = np.isinf(numeric).sum()

                            passed = non_null_count > 0 and inf_count == 0
                            msg = f"{non_null_count}/{len(df)} valid, {inf_count} infinite"
                            self.log_test(f"Numeric: {dataset}.{field}", passed, msg)
                        except Exception as e:
                            self.log_test(f"Numeric: {dataset}.{field}", False, str(e))

    def test_data_ranges(self):
        """Test that data values are in reasonable ranges"""
        print("\n" + "=" * 80)
        print("DATA RANGE TESTS")
        print("=" * 80)

        # Book-to-market ratio should be positive (with some exceptions)
        if 'bm_opp' in self.data:
            df = self.data['bm_opp']
            if 'bm' in df.columns:
                bm = pd.to_numeric(df['bm'], errors='coerce')
                positive_pct = (bm > 0).sum() / bm.notna().sum() * 100
                passed = positive_pct > 90
                msg = f"{positive_pct:.2f}% positive values"
                self.log_test("BM ratio positivity", passed, msg)

        # Market returns should be between -100% and +100% for daily data
        if 'mktrf' in self.data:
            df = self.data['mktrf']
            if 'mktrf' in df.columns:
                returns = pd.to_numeric(df['mktrf'], errors='coerce')
                in_range = ((returns > -1) & (returns < 1)).sum()
                total = returns.notna().sum()
                pct = in_range / total * 100
                passed = pct > 99
                msg = f"{pct:.2f}% in range [-1, 1]"
                self.log_test("Market returns range", passed, msg)

        # Prices should be positive
        if 'tic_quarter_marketcap' in self.data:
            df = self.data['tic_quarter_marketcap']
            if 'prccd' in df.columns:
                prices = pd.to_numeric(df['prccd'], errors='coerce')
                positive_pct = (prices > 0).sum() / prices.notna().sum() * 100
                passed = positive_pct > 99
                msg = f"{positive_pct:.2f}% positive prices"
                self.log_test("Stock prices positivity", passed, msg)

    def test_data_consistency(self):
        """Test data consistency across datasets"""
        print("\n" + "=" * 80)
        print("DATA CONSISTENCY TESTS")
        print("=" * 80)

        # Check if tickers in bm_opp exist in other datasets
        if 'bm_opp' in self.data and 'sp500ccm' in self.data:
            bm_tickers = set(self.data['bm_opp']['TICKER'].dropna().unique())
            sp500_tickers = set(self.data['sp500ccm']['ticker'].dropna().unique())

            overlap = len(bm_tickers & sp500_tickers)
            overlap_pct = overlap / len(bm_tickers) * 100 if len(bm_tickers) > 0 else 0

            passed = overlap_pct > 50
            msg = f"{overlap}/{len(bm_tickers)} tickers ({overlap_pct:.1f}%) in both datasets"
            self.log_test("Ticker consistency (bm_opp vs sp500ccm)", passed, msg)

        # Check date overlap between mktrf and treasury bills
        if 'mktrf' in self.data:
            mktrf_df = self.data['mktrf']
            mktrf_df['Date'] = pd.to_datetime(mktrf_df['Date'])

            try:
                # Load one treasury bill file
                tb_df = pd.read_csv('us_om_treasury_bill_rate/2020.csv')
                tb_df['Date'] = pd.to_datetime(tb_df['Date'])

                mktrf_dates = set(mktrf_df['Date'].dt.date)
                tb_dates = set(tb_df['Date'].dt.date)
                overlap = len(mktrf_dates & tb_dates)

                passed = overlap > 0
                msg = f"{overlap} overlapping dates in 2020"
                self.log_test("Date overlap (mktrf vs treasury bills)", passed, msg)
            except Exception as e:
                self.log_test("Date overlap (mktrf vs treasury bills)", False, str(e))

    def test_statistical_properties(self):
        """Test statistical properties of key variables"""
        print("\n" + "=" * 80)
        print("STATISTICAL PROPERTY TESTS")
        print("=" * 80)

        # Market returns should have reasonable mean and std
        if 'mktrf' in self.data:
            df = self.data['mktrf']
            if 'mktrf' in df.columns:
                returns = pd.to_numeric(df['mktrf'], errors='coerce')
                mean_ret = returns.mean()
                std_ret = returns.std()

                # Daily returns typically have small mean and std < 0.05
                mean_reasonable = abs(mean_ret) < 0.01
                std_reasonable = 0.005 < std_ret < 0.05

                self.log_test(
                    "Market returns mean",
                    mean_reasonable,
                    f"Mean: {mean_ret:.6f}"
                )
                self.log_test(
                    "Market returns std",
                    std_reasonable,
                    f"Std: {std_ret:.6f}"
                )

        # BM ratios should have reasonable distribution
        if 'bm_opp' in self.data:
            df = self.data['bm_opp']
            if 'bm' in df.columns:
                bm = pd.to_numeric(df['bm'], errors='coerce')
                median_bm = bm.median()

                # Median BM typically between 0.2 and 1.0
                passed = 0.1 < median_bm < 2.0
                self.log_test(
                    "BM ratio median",
                    passed,
                    f"Median: {median_bm:.3f}"
                )

    def generate_report(self):
        """Generate final test report"""
        print("\n" + "=" * 80)
        print("TEST SUMMARY REPORT")
        print("=" * 80)

        total_tests = self.passed + self.failed
        pass_rate = (self.passed / total_tests * 100) if total_tests > 0 else 0

        print(f"\nTotal Tests Run: {total_tests}")
        print(f"Passed: {self.passed} ✅")
        print(f"Failed: {self.failed} ❌")
        print(f"Pass Rate: {pass_rate:.1f}%")

        if self.failed > 0:
            print("\n⚠️  FAILED TESTS:")
            for result in self.test_results:
                if "❌" in result['status']:
                    print(f"  - {result['test']}")
                    if result['message']:
                        print(f"    {result['message']}")

        print("\n" + "=" * 80)

        if self.failed == 0:
            print("🎉 ALL TESTS PASSED! Data is ready for analysis.")
        elif pass_rate >= 90:
            print("⚠️  MOSTLY PASSED. Minor issues to address.")
        elif pass_rate >= 75:
            print("⚠️  SOME FAILURES. Review failed tests.")
        else:
            print("❌ CRITICAL ISSUES. Data needs attention before analysis.")

        print("=" * 80)

        return pass_rate >= 90


def main():
    """Run all integrity tests"""
    print("\n🧪" * 40)
    print("DATA INTEGRITY TEST SUITE")
    print("Portfolio Management Data Validation")
    print("🧪" * 40)

    tester = DataIntegrityTester()

    # Run all test suites
    tester.test_file_existence()
    tester.test_data_loading()
    tester.test_column_presence()
    tester.test_date_formats()
    tester.test_numeric_fields()
    tester.test_data_ranges()
    tester.test_data_consistency()
    tester.test_statistical_properties()

    # Generate final report
    success = tester.generate_report()

    # Exit with appropriate code
    exit(0 if success else 1)


if __name__ == "__main__":
    main()
