"""
Great Expectations Validation Suite
Comprehensive data quality validation for the ETL pipeline
"""

import pandas as pd
import numpy as np
from pathlib import Path
import logging
from typing import Dict, List, Tuple

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ValidationSuite:
    """Comprehensive validation suite for dimensional model"""
    
    def __init__(self):
        self.validation_results = []
        self.critical_failures = []
        self.warnings = []
    
    def log_result(self, test_name: str, passed: bool, details: str, is_critical: bool = False):
        """Log validation result"""
        status = "✓ PASSED" if passed else "✗ FAILED"
        level = "CRITICAL" if is_critical and not passed else "WARNING" if not passed else "INFO"
        
        result = {
            'test': test_name,
            'passed': passed,
            'details': details,
            'critical': is_critical,
            'level': level
        }
        self.validation_results.append(result)
        
        if not passed and is_critical:
            self.critical_failures.append(test_name)
        if not passed:
            self.warnings.append(test_name)
        
        logging.log(
            logging.CRITICAL if is_critical and not passed else logging.WARNING if not passed else logging.INFO,
            f"{status} - {test_name}: {details}"
        )
    
    # ============================================================================
    # GRAIN CONSISTENCY EXPECTATIONS
    # ============================================================================
    
    def validate_grain_uniqueness(self, df_fact: pd.DataFrame) -> bool:
        """Validate that grain (year, quarter, provider, municipality, segment, technology) is unique"""
        logging.info("\n" + "="*70)
        logging.info("GRAIN CONSISTENCY EXPECTATIONS")
        logging.info("="*70)
        
        grain_columns = ['id_tiempo', 'id_empresa', 'id_municipio', 'id_segmento', 'id_tecnologia']
        
        total_rows = len(df_fact)
        unique_grains = df_fact[grain_columns].drop_duplicates()
        unique_count = len(unique_grains)
        
        passed = total_rows == unique_count
        details = f"Total rows: {total_rows:,}, Unique grain keys: {unique_count:,}"
        
        self.log_result(
            "Grain Uniqueness",
            passed,
            details,
            is_critical=True
        )
        
        return passed
    
    # ============================================================================
    # UNIQUENESS CONSTRAINTS EXPECTATIONS
    # ============================================================================
    
    def validate_fact_table_pk(self, df_fact: pd.DataFrame) -> bool:
        """Validate fact table primary key uniqueness"""
        logging.info("\n" + "="*70)
        logging.info("UNIQUENESS CONSTRAINTS")
        logging.info("="*70)
        
        pk_columns = ['id_tiempo', 'id_empresa', 'id_municipio', 'id_segmento', 'id_tecnologia']
        duplicates = df_fact[pk_columns].duplicated().sum()
        passed = duplicates == 0
        
        details = f"Duplicate PK rows: {duplicates}"
        self.log_result("Fact Table Primary Key Uniqueness", passed, details, is_critical=True)
        
        return passed
    
    def validate_dimension_pk(self, dim_dict: Dict[str, pd.DataFrame]) -> bool:
        """Validate all dimension table primary keys are unique"""
        all_passed = True
        
        for dim_name, df_dim in dim_dict.items():
            id_column = list(df_dim.columns)[0]  # First column is usually the ID
            duplicates = df_dim[id_column].duplicated().sum()
            passed = duplicates == 0
            all_passed = all_passed and passed
            
            details = f"Duplicate IDs: {duplicates} out of {len(df_dim):,} records"
            self.log_result(f"Dimension PK Uniqueness ({dim_name})", passed, details, is_critical=True)
        
        return all_passed
    
    # ============================================================================
    # NULL CHECKS EXPECTATIONS
    # ============================================================================
    
    def validate_fact_table_nulls(self, df_fact: pd.DataFrame) -> bool:
        """Validate no nulls in required fact table columns"""
        logging.info("\n" + "="*70)
        logging.info("NULL CHECKS")
        logging.info("="*70)
        
        required_columns = ['id_tiempo', 'id_empresa', 'id_municipio', 'id_segmento', 
                           'id_tecnologia', 'num_accesos', 'vel_downstream_mbps', 'vel_upstream_mbps']
        
        all_passed = True
        for col in required_columns:
            nulls = df_fact[col].isnull().sum()
            passed = nulls == 0
            all_passed = all_passed and passed
            
            details = f"Null count: {nulls} out of {len(df_fact):,}"
            self.log_result(f"No Nulls in {col}", passed, details, is_critical=True)
        
        return all_passed
    
    def validate_dimension_nulls(self, dim_dict: Dict[str, pd.DataFrame]) -> bool:
        """Validate no nulls in dimension key columns"""
        all_passed = True
        
        for dim_name, df_dim in dim_dict.items():
            key_column = list(df_dim.columns)[0]
            nulls = df_dim[key_column].isnull().sum()
            passed = nulls == 0
            all_passed = all_passed and passed
            
            details = f"Null PK count: {nulls} out of {len(df_dim):,}"
            self.log_result(f"No Nulls in {dim_name} PK", passed, details, is_critical=True)
        
        return all_passed
    
    # ============================================================================
    # NUMERICAL RANGES EXPECTATIONS
    # ============================================================================
    
    def validate_measure_ranges(self, df_fact: pd.DataFrame) -> bool:
        """Validate all measures are within expected ranges"""
        logging.info("\n" + "="*70)
        logging.info("NUMERICAL RANGES")
        logging.info("="*70)
        
        all_passed = True
        
        # num_accesos should be > 0
        accesos_valid = (df_fact['num_accesos'] > 0).sum()
        accesos_invalid = (df_fact['num_accesos'] <= 0).sum()
        passed = accesos_invalid == 0
        all_passed = all_passed and passed
        
        details = f"Valid (>0): {accesos_valid:,}, Invalid: {accesos_invalid}"
        self.log_result("num_accesos Range (>0)", passed, details, is_critical=False)
        
        # Velocidades should be >= 0
        vel_down_valid = (df_fact['vel_downstream_mbps'] >= 0).sum()
        vel_down_invalid = (df_fact['vel_downstream_mbps'] < 0).sum()
        passed = vel_down_invalid == 0
        all_passed = all_passed and passed
        
        details = f"Valid (>=0): {vel_down_valid:,}, Invalid: {vel_down_invalid}"
        self.log_result("vel_downstream_mbps Range (>=0)", passed, details, is_critical=False)
        
        vel_up_valid = (df_fact['vel_upstream_mbps'] >= 0).sum()
        vel_up_invalid = (df_fact['vel_upstream_mbps'] < 0).sum()
        passed = vel_up_invalid == 0
        all_passed = all_passed and passed
        
        details = f"Valid (>=0): {vel_up_valid:,}, Invalid: {vel_up_invalid}"
        self.log_result("vel_upstream_mbps Range (>=0)", passed, details, is_critical=False)
        
        # Velocidades realistic ranges (0-10000 Mbps)
        vel_down_realistic = ((df_fact['vel_downstream_mbps'] >= 0) & 
                             (df_fact['vel_downstream_mbps'] <= 10000)).sum()
        vel_down_unrealistic = ((df_fact['vel_downstream_mbps'] < 0) | 
                               (df_fact['vel_downstream_mbps'] > 10000)).sum()
        passed = vel_down_unrealistic == 0
        
        details = f"Realistic (0-10000): {vel_down_realistic:,}, Unrealistic: {vel_down_unrealistic}"
        self.log_result("vel_downstream_mbps Realistic Range", passed, details, is_critical=False)
        
        return all_passed
    
    # ============================================================================
    # REFERENTIAL INTEGRITY EXPECTATIONS
    # ============================================================================
    
    def validate_referential_integrity(self, df_fact: pd.DataFrame, 
                                      dim_dict: Dict[str, pd.DataFrame]) -> bool:
        """Validate all foreign keys reference valid primary keys"""
        logging.info("\n" + "="*70)
        logging.info("REFERENTIAL INTEGRITY")
        logging.info("="*70)
        
        all_passed = True
        
        # FK checks
        fk_checks = [
            ('id_tiempo', dim_dict['dim_tiempo'], 'tiempo'),
            ('id_empresa', dim_dict['dim_empresa'], 'empresa'),
            ('id_municipio', dim_dict['dim_municipio'], 'municipio'),
            ('id_segmento', dim_dict['dim_segmento'], 'segmento'),
            ('id_tecnologia', dim_dict['dim_tecnologia'], 'tecnologia'),
        ]
        
        for fk_col, dim_df, dim_name in fk_checks:
            pk_col = list(dim_df.columns)[0]
            valid_pks = set(dim_df[pk_col].unique())
            fact_fks = set(df_fact[fk_col].unique())
            
            orphaned = fact_fks - valid_pks
            passed = len(orphaned) == 0
            all_passed = all_passed and passed
            
            details = f"Valid refs: {len(fact_fks & valid_pks):,}, Orphaned: {len(orphaned)}"
            self.log_result(f"Referential Integrity ({fk_col} → dim_{dim_name})", 
                           passed, details, is_critical=True)
        
        return all_passed
    
    # ============================================================================
    # LOGICAL CONSISTENCY EXPECTATIONS
    # ============================================================================
    
    def validate_temporal_coverage(self, df_fact: pd.DataFrame, dim_tiempo: pd.DataFrame) -> bool:
        """Validate temporal coverage is complete"""
        logging.info("\n" + "="*70)
        logging.info("LOGICAL CONSISTENCY")
        logging.info("="*70)
        
        expected_periods = len(dim_tiempo)
        actual_periods = df_fact['id_tiempo'].nunique()
        passed = expected_periods == actual_periods
        
        details = f"Expected periods: {expected_periods}, Actual: {actual_periods}"
        self.log_result("Temporal Coverage Completeness", passed, details, is_critical=False)
        
        return passed
    
    def validate_source_distribution(self, df_fact: pd.DataFrame) -> bool:
        """Validate both data sources are represented"""
        source_counts = df_fact['source'].value_counts().to_dict()
        passed = 'Dataset1' in source_counts and 'Dataset2' in source_counts
        
        details = f"Dataset1: {source_counts.get('Dataset1', 0):,}, Dataset2: {source_counts.get('Dataset2', 0):,}"
        self.log_result("Source Distribution (Both Datasets)", passed, details, is_critical=False)
        
        return passed
    
    def validate_no_outliers_accesos(self, df_fact: pd.DataFrame) -> bool:
        """Validate accesos distribution for extreme outliers"""
        Q1 = df_fact['num_accesos'].quantile(0.25)
        Q3 = df_fact['num_accesos'].quantile(0.75)
        IQR = Q3 - Q1
        
        lower_bound = Q1 - 1.5 * IQR
        upper_bound = Q3 + 1.5 * IQR
        
        outliers = ((df_fact['num_accesos'] < lower_bound) | 
                   (df_fact['num_accesos'] > upper_bound)).sum()
        
        # Allow up to 5% moderate outliers
        outlier_pct = outliers / len(df_fact) * 100
        passed = outlier_pct <= 5.0
        
        details = f"Outliers: {outliers} ({outlier_pct:.2f}%) - {'Acceptable' if passed else 'High'}"
        self.log_result("Outliers in num_accesos (IQR method)", passed, details, is_critical=False)
        
        return passed
    
    # ============================================================================
    # SUMMARY REPORT
    # ============================================================================
    
    def generate_report(self) -> str:
        """Generate validation report"""
        total_tests = len(self.validation_results)
        passed_tests = sum(1 for r in self.validation_results if r['passed'])
        failed_tests = total_tests - passed_tests
        critical_failed = len(self.critical_failures)
        
        report = "\n" + "="*70 + "\n"
        report += "DATA VALIDATION REPORT\n"
        report += "="*70 + "\n\n"
        
        report += f"Total Tests: {total_tests}\n"
        report += f"Passed: {passed_tests} ✓\n"
        report += f"Failed: {failed_tests} ✗\n"
        report += f"Critical Failures: {critical_failed}\n\n"
        
        if self.critical_failures:
            report += "CRITICAL FAILURES:\n"
            for test in self.critical_failures:
                report += f"  ✗ {test}\n"
            report += "\n"
        
        if self.warnings:
            report += "WARNINGS:\n"
            for test in self.warnings:
                report += f"  ⚠ {test}\n"
            report += "\n"
        
        report += "DETAILED RESULTS:\n"
        report += "-"*70 + "\n"
        for result in self.validation_results:
            status = "✓" if result['passed'] else "✗"
            level_marker = "🔴 CRITICAL" if result['critical'] and not result['passed'] else ""
            report += f"{status} {result['test']}: {result['details']} {level_marker}\n"
        
        report += "\n" + "="*70 + "\n\n"
        
        if critical_failed == 0:
            report += "✅ ALL CRITICAL VALIDATIONS PASSED\n"
            report += "Pipeline is ready for production load.\n"
        else:
            report += "⛔ CRITICAL VALIDATIONS FAILED\n"
            report += "Address critical failures before proceeding to load.\n"
        
        report += "\n" + "="*70 + "\n"
        
        return report


def run_validation_suite(
    df_fact: pd.DataFrame,
    dim_dict: Dict[str, pd.DataFrame],
) -> Tuple[bool, str, List[Dict[str, object]]]:
    """Run complete validation suite"""
    
    suite = ValidationSuite()
    
    # Run all validations
    suite.validate_grain_uniqueness(df_fact)
    suite.validate_fact_table_pk(df_fact)
    suite.validate_dimension_pk(dim_dict)
    suite.validate_fact_table_nulls(df_fact)
    suite.validate_dimension_nulls(dim_dict)
    suite.validate_measure_ranges(df_fact)
    suite.validate_referential_integrity(df_fact, dim_dict)
    suite.validate_temporal_coverage(df_fact, dim_dict['dim_tiempo'])
    suite.validate_source_distribution(df_fact)
    suite.validate_no_outliers_accesos(df_fact)
    
    # Generate report
    report = suite.generate_report()
    
    # Determine pass/fail
    all_critical_passed = len(suite.critical_failures) == 0
    
    return all_critical_passed, report, suite.validation_results


def validate_all(
    fact_table: pd.DataFrame,
    dim_tiempo: pd.DataFrame,
    dim_empresa: pd.DataFrame,
    dim_municipio: pd.DataFrame,
    dim_segmento: pd.DataFrame,
    dim_tecnologia: pd.DataFrame,
) -> bool:
    """
    Backward-compatible wrapper used by main.py and the Airflow DAG.
    Returns True when all critical checks pass.
    """
    dim_dict = {
        "dim_tiempo": dim_tiempo,
        "dim_empresa": dim_empresa,
        "dim_municipio": dim_municipio,
        "dim_segmento": dim_segmento,
        "dim_tecnologia": dim_tecnologia,
    }

    all_critical_passed, report, _ = run_validation_suite(fact_table, dim_dict)
    logging.info(report)
    return all_critical_passed


if __name__ == "__main__":
    print("Great Expectations Validation Suite loaded.")
    print("Use run_validation_suite(df_fact, dim_dict) to run validations.")
