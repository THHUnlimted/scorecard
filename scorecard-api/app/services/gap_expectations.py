"""Great Expectations validation suites for cross-bureau tradeline data.

Defines expectation suites that validate:
1. Tradeline data quality (creditor name present, valid bureau, non-negative balance)
2. Cross-bureau presence (tradeline should exist at all 3 bureaus)
3. Balance consistency (balances within tolerance across bureaus)

Results feed into the gap detection pipeline to identify actionable gaps.
"""

import logging
from dataclasses import dataclass, field
from typing import Optional

import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ExpectationResult:
    """Result of a single expectation check."""

    expectation_type: str
    success: bool
    column: Optional[str] = None
    details: dict = field(default_factory=dict)


@dataclass
class SuiteValidationResult:
    """Aggregate result of a validation suite."""

    suite_name: str
    success: bool
    results: list[ExpectationResult] = field(default_factory=list)
    statistics: dict = field(default_factory=dict)


def _try_ge_validation(records: list[dict], suite_name: str) -> Optional[SuiteValidationResult]:
    """Attempt to run Great Expectations validation.

    Returns None if GE is not available or fails to initialize.
    Falls back to manual validation in that case.
    """
    try:
        import great_expectations as gx

        context = gx.get_context()
        df = pd.DataFrame(records)

        datasource = context.sources.add_or_update_pandas(f"{suite_name}_ds")
        asset = datasource.add_dataframe_asset(name=f"{suite_name}_asset")
        batch_request = asset.build_batch_request(dataframe=df)

        try:
            context.get_expectation_suite(suite_name)
        except Exception:
            context.add_expectation_suite(suite_name)

        validator = context.get_validator(
            batch_request=batch_request,
            expectation_suite_name=suite_name,
        )

        if suite_name == "tradeline_quality":
            validator.expect_column_values_to_not_be_null("creditor_name")
            validator.expect_column_values_to_be_in_set(
                "bureau", ["experian", "equifax", "transunion"]
            )
            if "reported_balance" in df.columns:
                non_null_mask = df["reported_balance"].notna()
                if non_null_mask.any():
                    validator.expect_column_values_to_be_between(
                        "reported_balance",
                        min_value=0,
                        mostly=1.0,
                    )

        elif suite_name == "bureau_presence":
            for bureau_col in ["experian", "equifax", "transunion"]:
                if bureau_col in df.columns:
                    validator.expect_column_values_to_be_in_set(
                        bureau_col, [True]
                    )

        validation = validator.validate()
        ge_results = []
        for r in validation.results:
            ge_results.append(
                ExpectationResult(
                    expectation_type=r.expectation_config.expectation_type,
                    success=r.success,
                    column=r.expectation_config.kwargs.get("column"),
                    details={"element_count": r.result.get("element_count", 0)},
                )
            )

        return SuiteValidationResult(
            suite_name=suite_name,
            success=validation.success,
            results=ge_results,
            statistics=dict(validation.statistics) if validation.statistics else {},
        )
    except Exception:
        logger.debug(
            "Great Expectations validation failed for suite '%s', "
            "falling back to manual validation",
            suite_name,
            exc_info=True,
        )
        return None


class GapExpectationService:
    """Validates tradeline data quality using Great Expectations suites.

    Falls back to manual validation if GE is unavailable or fails,
    ensuring gap detection always produces results.
    """

    def validate_tradeline_quality(
        self, records: list[dict]
    ) -> SuiteValidationResult:
        """Suite 1: Validate data quality of tradeline records.

        Expectations:
        - creditor_name is not null
        - bureau is one of [experian, equifax, transunion]
        - reported_balance >= 0 (when present)
        """
        if not records:
            return SuiteValidationResult(
                suite_name="tradeline_quality",
                success=True,
                statistics={"evaluated_expectations": 0, "successful_expectations": 0},
            )

        # Try GE first
        ge_result = _try_ge_validation(records, "tradeline_quality")
        if ge_result is not None:
            return ge_result

        # Manual fallback
        return self._manual_tradeline_quality(records)

    def validate_cross_bureau_presence(
        self, presence_records: list[dict]
    ) -> SuiteValidationResult:
        """Suite 2: Validate tradelines are present at all 3 bureaus.

        Input: list of dicts with keys:
            canonical_key, experian (bool), equifax (bool), transunion (bool)

        Failed expectations indicate tradelines missing at specific bureaus.
        """
        if not presence_records:
            return SuiteValidationResult(
                suite_name="bureau_presence",
                success=True,
                statistics={"evaluated_expectations": 0, "successful_expectations": 0},
            )

        ge_result = _try_ge_validation(presence_records, "bureau_presence")
        if ge_result is not None:
            return ge_result

        return self._manual_bureau_presence(presence_records)

    def validate_balance_consistency(
        self,
        balance_records: list[dict],
        tolerance_pct: float = 10.0,
    ) -> SuiteValidationResult:
        """Suite 3: Validate balance consistency across bureaus.

        Input: list of dicts with keys:
            canonical_key, balance_variance_pct

        Balances exceeding tolerance_pct are flagged.
        """
        if not balance_records:
            return SuiteValidationResult(
                suite_name="balance_consistency",
                success=True,
                statistics={"evaluated_expectations": 0, "successful_expectations": 0},
            )

        results = []
        failures = 0
        for rec in balance_records:
            variance = rec.get("balance_variance_pct", 0.0)
            ok = variance <= tolerance_pct
            if not ok:
                failures += 1
            results.append(
                ExpectationResult(
                    expectation_type="expect_balance_within_tolerance",
                    success=ok,
                    details={
                        "canonical_key": rec.get("canonical_key"),
                        "balance_variance_pct": variance,
                        "tolerance_pct": tolerance_pct,
                    },
                )
            )

        return SuiteValidationResult(
            suite_name="balance_consistency",
            success=failures == 0,
            results=results,
            statistics={
                "evaluated_expectations": len(balance_records),
                "successful_expectations": len(balance_records) - failures,
            },
        )

    # ------------------------------------------------------------------
    # Manual fallback validators
    # ------------------------------------------------------------------

    def _manual_tradeline_quality(
        self, records: list[dict]
    ) -> SuiteValidationResult:
        """Manual validation when GE is unavailable."""
        results = []
        valid_bureaus = {"experian", "equifax", "transunion"}

        # Check creditor_name not null
        null_names = sum(1 for r in records if not r.get("creditor_name"))
        results.append(
            ExpectationResult(
                expectation_type="expect_column_values_to_not_be_null",
                success=null_names == 0,
                column="creditor_name",
                details={"unexpected_count": null_names},
            )
        )

        # Check bureau values
        invalid_bureaus = sum(
            1 for r in records if r.get("bureau") not in valid_bureaus
        )
        results.append(
            ExpectationResult(
                expectation_type="expect_column_values_to_be_in_set",
                success=invalid_bureaus == 0,
                column="bureau",
                details={"unexpected_count": invalid_bureaus},
            )
        )

        # Check non-negative balance
        negative_balances = sum(
            1
            for r in records
            if r.get("reported_balance") is not None
            and r["reported_balance"] < 0
        )
        results.append(
            ExpectationResult(
                expectation_type="expect_column_values_to_be_between",
                success=negative_balances == 0,
                column="reported_balance",
                details={"unexpected_count": negative_balances},
            )
        )

        all_ok = all(r.success for r in results)
        return SuiteValidationResult(
            suite_name="tradeline_quality",
            success=all_ok,
            results=results,
            statistics={
                "evaluated_expectations": len(results),
                "successful_expectations": sum(1 for r in results if r.success),
            },
        )

    def _manual_bureau_presence(
        self, presence_records: list[dict]
    ) -> SuiteValidationResult:
        """Manual validation of cross-bureau presence."""
        results = []
        for bureau in ["experian", "equifax", "transunion"]:
            missing = sum(
                1 for r in presence_records if not r.get(bureau, False)
            )
            results.append(
                ExpectationResult(
                    expectation_type="expect_column_values_to_be_in_set",
                    success=missing == 0,
                    column=bureau,
                    details={
                        "unexpected_count": missing,
                        "missing_keys": [
                            r["canonical_key"]
                            for r in presence_records
                            if not r.get(bureau, False)
                        ],
                    },
                )
            )

        all_ok = all(r.success for r in results)
        return SuiteValidationResult(
            suite_name="bureau_presence",
            success=all_ok,
            results=results,
            statistics={
                "evaluated_expectations": len(results),
                "successful_expectations": sum(1 for r in results if r.success),
            },
        )
