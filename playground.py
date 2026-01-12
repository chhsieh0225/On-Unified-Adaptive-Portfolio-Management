#!/usr/bin/env python3
"""
Playground for exploring On-Unified-Adaptive-Portfolio-Management datasets
This script loads, validates, and explores all financial datasets
"""

import pandas as pd
import numpy as np
from pathlib import Path
import warnings
import zipfile
from datetime import datetime

warnings.filterwarnings('ignore')

class PortfolioDataExplorer:
    """Explore and validate portfolio management datasets"""

    def __init__(self, base_path='.'):
        self.base_path = Path(base_path)
        self.datasets = {}

    def load_all_data(self):
        """Load all datasets into memory"""
        print("=" * 80)
        print("LOADING ALL DATASETS")
        print("=" * 80)

        # Load CSV files
        csv_files = {
            'bm_opp': 'bm_opp.csv',
            'investment': 'investment.csv',
            'mktrf': 'mktrf.csv',
            'sp500ccm': 'sp500ccm.csv',
            'value_weighted_return': 'value_weighted_return.csv'
        }

        for name, filename in csv_files.items():
            filepath = self.base_path / filename
            print(f"\n📂 Loading {name} from {filename}...")
            try:
                df = pd.read_csv(filepath)
                self.datasets[name] = df
                print(f"   ✓ Loaded: {len(df):,} rows, {len(df.columns)} columns")
                print(f"   Columns: {list(df.columns)}")
            except Exception as e:
                print(f"   ✗ Error loading {name}: {e}")

        # Load zipped file
        print(f"\n📦 Loading tic_quarter_marketcap from ZIP...")
        try:
            with zipfile.ZipFile(self.base_path / 'tic_quarter_marketcap.csv.zip', 'r') as zip_ref:
                csv_filename = zip_ref.namelist()[0]
                with zip_ref.open(csv_filename) as f:
                    df = pd.read_csv(f)
                    self.datasets['tic_quarter_marketcap'] = df
                    print(f"   ✓ Loaded: {len(df):,} rows, {len(df.columns)} columns")
                    print(f"   Columns: {list(df.columns)}")
        except Exception as e:
            print(f"   ✗ Error loading zipped file: {e}")

        # Load treasury bill rates
        print(f"\n💵 Loading US Treasury Bill Rates (2010-2023)...")
        tb_path = self.base_path / 'us_om_treasury_bill_rate'
        tb_files = sorted(tb_path.glob('*.csv'))
        tb_dfs = []

        for tb_file in tb_files:
            try:
                df = pd.read_csv(tb_file)
                tb_dfs.append(df)
            except Exception as e:
                print(f"   ✗ Error loading {tb_file.name}: {e}")

        if tb_dfs:
            self.datasets['treasury_bills'] = pd.concat(tb_dfs, ignore_index=True)
            print(f"   ✓ Loaded: {len(self.datasets['treasury_bills']):,} rows from {len(tb_files)} files")
            print(f"   Columns: {list(self.datasets['treasury_bills'].columns[:5])}...")

        return self.datasets

    def validate_data(self):
        """Validate data quality and check for issues"""
        print("\n" + "=" * 80)
        print("DATA VALIDATION")
        print("=" * 80)

        for name, df in self.datasets.items():
            print(f"\n📊 Dataset: {name}")
            print(f"   Shape: {df.shape}")

            # Check for missing values
            missing = df.isnull().sum()
            if missing.sum() > 0:
                print(f"   ⚠️  Missing values found:")
                for col, count in missing[missing > 0].items():
                    pct = (count / len(df)) * 100
                    print(f"      - {col}: {count:,} ({pct:.2f}%)")
            else:
                print(f"   ✓ No missing values")

            # Check for duplicates
            dupes = df.duplicated().sum()
            if dupes > 0:
                print(f"   ⚠️  Duplicate rows: {dupes:,}")
            else:
                print(f"   ✓ No duplicate rows")

            # Data types
            print(f"   Data types: {df.dtypes.value_counts().to_dict()}")

    def explore_bm_opp(self):
        """Explore book-to-market and operating profitability data"""
        print("\n" + "=" * 80)
        print("BOOK-TO-MARKET & OPERATING PROFITABILITY ANALYSIS")
        print("=" * 80)

        df = self.datasets.get('bm_opp')
        if df is None:
            print("Dataset not loaded")
            return

        print(f"\n📈 Sample data:")
        print(df.head(10))

        print(f"\n📊 Summary statistics:")
        print(df[['bm', 'opmbd']].describe())

        # Date range
        if 'qdate' in df.columns:
            df['qdate'] = pd.to_datetime(df['qdate'])
            print(f"\n📅 Date range: {df['qdate'].min()} to {df['qdate'].max()}")

        # Unique tickers
        if 'TICKER' in df.columns:
            print(f"\n🏢 Unique tickers: {df['TICKER'].nunique():,}")
            print(f"   Top 10 by record count:")
            print(df['TICKER'].value_counts().head(10))

    def explore_market_data(self):
        """Explore market risk premium and returns"""
        print("\n" + "=" * 80)
        print("MARKET DATA ANALYSIS (MKT-RF & VALUE-WEIGHTED RETURNS)")
        print("=" * 80)

        # Market risk premium
        mktrf = self.datasets.get('mktrf')
        if mktrf is not None:
            mktrf['Date'] = pd.to_datetime(mktrf['Date'])
            print(f"\n📈 Market Risk Premium (Mkt-Rf):")
            print(f"   Date range: {mktrf['Date'].min()} to {mktrf['Date'].max()}")
            print(f"   Records: {len(mktrf):,}")
            print(f"\n   Summary statistics:")
            print(mktrf['mktrf'].describe())

            # Annualized stats
            daily_mean = mktrf['mktrf'].mean()
            daily_std = mktrf['mktrf'].std()
            annual_return = (1 + daily_mean) ** 252 - 1
            annual_vol = daily_std * np.sqrt(252)
            sharpe = annual_return / annual_vol if annual_vol != 0 else 0

            print(f"\n   Annualized metrics (assuming 252 trading days):")
            print(f"   - Expected return: {annual_return*100:.2f}%")
            print(f"   - Volatility: {annual_vol*100:.2f}%")
            print(f"   - Sharpe ratio: {sharpe:.3f}")

        # Value-weighted returns
        vwr = self.datasets.get('value_weighted_return')
        if vwr is not None:
            print(f"\n📊 Value-Weighted Returns:")
            print(f"   Shape: {vwr.shape}")
            print(f"   Columns: {list(vwr.columns)}")
            print(f"\n   Sample:")
            print(vwr.head())

    def explore_sp500_data(self):
        """Explore S&P 500 constituent data"""
        print("\n" + "=" * 80)
        print("S&P 500 CONSTITUENT DATA ANALYSIS")
        print("=" * 80)

        df = self.datasets.get('sp500ccm')
        if df is None:
            print("Dataset not loaded")
            return

        print(f"\n📊 Dataset shape: {df.shape}")
        print(f"\n   Columns: {list(df.columns)}")
        print(f"\n   Sample data:")
        print(df.head())

        print(f"\n   Summary statistics:")
        print(df.describe())

    def explore_treasury_bills(self):
        """Explore treasury bill rates (risk-free rate)"""
        print("\n" + "=" * 80)
        print("US TREASURY BILL RATES ANALYSIS")
        print("=" * 80)

        df = self.datasets.get('treasury_bills')
        if df is None:
            print("Dataset not loaded")
            return

        df['Date'] = pd.to_datetime(df['Date'])
        print(f"\n📅 Date range: {df['Date'].min()} to {df['Date'].max()}")
        print(f"   Total records: {len(df):,}")

        # Get rate columns (coupon equivalent)
        rate_cols = [col for col in df.columns if 'COUPON EQUIVALENT' in col]
        print(f"\n📊 Available maturities: {len(rate_cols)}")
        for col in rate_cols:
            print(f"   - {col}")

        # Summary stats for 13-week (3-month) T-bill - common risk-free proxy
        if '13 WEEKS COUPON EQUIVALENT' in df.columns:
            print(f"\n💵 13-Week T-Bill (3-month) Statistics:")
            rates = pd.to_numeric(df['13 WEEKS COUPON EQUIVALENT'], errors='coerce')
            print(rates.describe())

            # Recent rates
            recent = df.nlargest(5, 'Date')[['Date', '13 WEEKS COUPON EQUIVALENT']]
            print(f"\n   Most recent rates:")
            print(recent.to_string(index=False))

    def explore_market_cap_data(self):
        """Explore quarterly market cap data"""
        print("\n" + "=" * 80)
        print("QUARTERLY MARKET CAPITALIZATION ANALYSIS")
        print("=" * 80)

        df = self.datasets.get('tic_quarter_marketcap')
        if df is None:
            print("Dataset not loaded")
            return

        print(f"\n📊 Dataset shape: {df.shape}")
        print(f"   Columns: {list(df.columns)}")
        print(f"\n   Sample data:")
        print(df.head(10))

        print(f"\n   Summary statistics:")
        print(df.describe())

    def test_data_relationships(self):
        """Test relationships between datasets"""
        print("\n" + "=" * 80)
        print("TESTING DATA RELATIONSHIPS")
        print("=" * 80)

        # Check if dates align across datasets
        print("\n🔗 Date Range Alignment:")

        date_ranges = {}

        # Market risk premium
        if 'mktrf' in self.datasets:
            df = self.datasets['mktrf']
            df['Date'] = pd.to_datetime(df['Date'])
            date_ranges['mktrf'] = (df['Date'].min(), df['Date'].max())

        # Treasury bills
        if 'treasury_bills' in self.datasets:
            df = self.datasets['treasury_bills']
            df['Date'] = pd.to_datetime(df['Date'])
            date_ranges['treasury_bills'] = (df['Date'].min(), df['Date'].max())

        # Book-to-market
        if 'bm_opp' in self.datasets:
            df = self.datasets['bm_opp']
            if 'qdate' in df.columns:
                df['qdate'] = pd.to_datetime(df['qdate'])
                date_ranges['bm_opp'] = (df['qdate'].min(), df['qdate'].max())

        for name, (start, end) in date_ranges.items():
            print(f"   {name:20} : {start.strftime('%Y-%m-%d')} to {end.strftime('%Y-%m-%d')}")

        print("\n✓ Data relationship tests completed")

    def generate_summary_report(self):
        """Generate a comprehensive summary report"""
        print("\n" + "=" * 80)
        print("SUMMARY REPORT")
        print("=" * 80)

        print(f"\n📦 Total datasets loaded: {len(self.datasets)}")

        total_rows = sum(len(df) for df in self.datasets.values())
        print(f"📊 Total records: {total_rows:,}")

        print(f"\n📋 Dataset Summary:")
        for name, df in self.datasets.items():
            memory_mb = df.memory_usage(deep=True).sum() / 1024 / 1024
            print(f"   {name:25} : {len(df):>10,} rows x {len(df.columns):>3} cols ({memory_mb:.2f} MB)")

        print("\n✅ All datasets loaded and validated successfully!")
        print("🎯 Ready for portfolio management analysis")


def main():
    """Main execution function"""
    print("\n" + "🚀" * 40)
    print("PORTFOLIO MANAGEMENT DATA PLAYGROUND")
    print("🚀" * 40)
    print(f"\nStarted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Initialize explorer
    explorer = PortfolioDataExplorer()

    # Load all data
    try:
        explorer.load_all_data()
    except Exception as e:
        print(f"\n❌ Error loading data: {e}")
        return

    # Validate data
    try:
        explorer.validate_data()
    except Exception as e:
        print(f"\n❌ Error validating data: {e}")

    # Explore individual datasets
    try:
        explorer.explore_bm_opp()
        explorer.explore_market_data()
        explorer.explore_sp500_data()
        explorer.explore_treasury_bills()
        explorer.explore_market_cap_data()
    except Exception as e:
        print(f"\n❌ Error during exploration: {e}")

    # Test relationships
    try:
        explorer.test_data_relationships()
    except Exception as e:
        print(f"\n❌ Error testing relationships: {e}")

    # Generate summary
    try:
        explorer.generate_summary_report()
    except Exception as e:
        print(f"\n❌ Error generating summary: {e}")

    print(f"\n\nCompleted at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)


if __name__ == "__main__":
    main()
