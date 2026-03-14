"""Tests for account type, payment status, and payment history mapping."""

from app.services.report_parser.account_type_mapping import (
    count_late_payments,
    extract_payment_symbols,
    map_account_type,
    map_payment_status,
    map_scoring_model,
)


class TestMapAccountType:
    """map_account_type() maps bureau terms to AccountType values."""

    def test_credit_card(self):
        assert map_account_type("Credit Card") == "credit_card"

    def test_bank_card(self):
        assert map_account_type("Bank Card") == "credit_card"

    def test_revolving(self):
        assert map_account_type("Revolving") == "credit_card"

    def test_revolving_shorthand(self):
        assert map_account_type("rev") == "credit_card"

    def test_auto_loan(self):
        assert map_account_type("Auto Loan") == "auto_loan"

    def test_automobile_loan(self):
        assert map_account_type("Automobile Loan") == "auto_loan"

    def test_vehicle_loan(self):
        assert map_account_type("Vehicle Loan") == "auto_loan"

    def test_mortgage(self):
        assert map_account_type("Mortgage") == "mortgage"

    def test_real_estate(self):
        assert map_account_type("Real Estate") == "mortgage"

    def test_conventional_real(self):
        assert map_account_type("Conventional Real Estate") == "mortgage"

    def test_student_loan(self):
        assert map_account_type("Student Loan") == "student_loan"

    def test_federal_student(self):
        assert map_account_type("Federal Student Loan") == "student_loan"

    def test_personal_loan(self):
        assert map_account_type("Personal Loan") == "personal_loan"

    def test_installment_shorthand(self):
        assert map_account_type("Installment") == "personal_loan"

    def test_home_equity(self):
        assert map_account_type("Home Equity") == "home_equity"

    def test_heloc(self):
        assert map_account_type("HELOC") == "home_equity"

    def test_collection(self):
        assert map_account_type("Collection") == "collection"

    def test_unknown_returns_other(self):
        assert map_account_type("Unknown Type XYZ") == "other"

    def test_open(self):
        assert map_account_type("Open") == "other"

    def test_line_of_credit(self):
        assert map_account_type("Line of Credit") == "other"

    def test_case_insensitive(self):
        assert map_account_type("CREDIT CARD") == "credit_card"

    def test_whitespace_stripped(self):
        assert map_account_type("  Mortgage  ") == "mortgage"


class TestMapPaymentStatus:
    """map_payment_status() maps bureau terms to PaymentStatus values."""

    def test_current(self):
        assert map_payment_status("Current") == "current"

    def test_pays_as_agreed(self):
        assert map_payment_status("Pays As Agreed") == "current"

    def test_open_never_late(self):
        assert map_payment_status("Open/Never late.") == "current"

    def test_charge_off(self):
        assert map_payment_status("Charge-Off") == "charge_off"

    def test_charged_off(self):
        assert map_payment_status("Charged Off") == "charge_off"

    def test_collection(self):
        assert map_payment_status("Collection") == "collection"

    def test_placed_for_collection(self):
        assert map_payment_status("Placed for Collection") == "collection"

    def test_30_days_late(self):
        assert map_payment_status("30 Days Late") == "late_30"

    def test_60_days_past_due(self):
        assert map_payment_status("60 days past due") == "late_60"

    def test_90_days_late(self):
        assert map_payment_status("90 Days Late") == "late_90"

    def test_120_days_late(self):
        assert map_payment_status("120 Days Late") == "late_120"

    def test_180_plus_late(self):
        assert map_payment_status("180+ Days Late") == "late_180"

    def test_closed(self):
        assert map_payment_status("Closed") == "closed"

    def test_paid_and_closed(self):
        assert map_payment_status("Paid and Closed") == "closed"

    def test_transferred(self):
        assert map_payment_status("Transferred") == "closed"

    def test_unknown_defaults_to_current(self):
        assert map_payment_status("Weird status xyz") == "current"

    def test_ok(self):
        assert map_payment_status("OK") == "current"


class TestCountLatePayments:
    """count_late_payments() counts 30/60/90+ late symbols."""

    def test_all_ok(self):
        assert count_late_payments(["OK", "OK", "OK", "OK"]) == (0, 0, 0)

    def test_mixed_late(self):
        history = ["OK", "30", "60", "90", "OK"]
        assert count_late_payments(history) == (1, 1, 1)

    def test_multiple_30(self):
        history = ["30", "30", "OK", "30"]
        assert count_late_payments(history) == (3, 0, 0)

    def test_charge_off_in_history(self):
        history = ["OK", "30", "CO"]
        assert count_late_payments(history) == (1, 0, 1)

    def test_empty_list(self):
        assert count_late_payments([]) == (0, 0, 0)

    def test_120_counts_as_90_plus(self):
        history = ["120", "150", "180"]
        assert count_late_payments(history) == (0, 0, 3)

    def test_symbols_case_insensitive(self):
        history = ["ok", "co"]
        assert count_late_payments(history) == (0, 0, 1)

    def test_whitespace_handled(self):
        history = [" 30 ", " OK "]
        assert count_late_payments(history) == (1, 0, 0)

    def test_dash_and_star_ignored(self):
        history = ["-", "*", "X"]
        assert count_late_payments(history) == (0, 0, 0)


class TestExtractPaymentSymbols:
    """extract_payment_symbols() filters dates and dollar amounts."""

    def test_standalone_30_detected(self):
        assert extract_payment_symbols("OK 30 OK") == ["30"]

    def test_standalone_60_90_detected(self):
        assert extract_payment_symbols("60 OK 90") == ["60", "90"]

    def test_charge_off_detected(self):
        assert extract_payment_symbols("OK CO OK") == ["CO"]

    def test_120_150_180_detected(self):
        assert extract_payment_symbols("120 150 180") == ["120", "150", "180"]

    def test_date_mm_dd_yyyy_filtered(self):
        """Dates like 01/30/2026 must not match as '30'."""
        assert extract_payment_symbols("01/30/2026 OK OK") == []

    def test_date_mm_dd_filtered(self):
        """Partial dates like 12/30 must not match."""
        assert extract_payment_symbols("12/30 OK OK") == []

    def test_date_month_day_filtered(self):
        """Calendar labels like 'Jan 30' must not match."""
        assert extract_payment_symbols("Jan 30 OK Feb 28 OK") == []

    def test_date_full_month_day_filtered(self):
        assert extract_payment_symbols("January 30 OK OK") == []

    def test_dollar_amount_filtered(self):
        """Dollar amounts like $30 must not match."""
        assert extract_payment_symbols("$30 OK $60 OK") == []

    def test_dollar_amount_with_cents_filtered(self):
        assert extract_payment_symbols("$30.00 OK $60.50") == []

    def test_dollar_amount_with_comma_filtered(self):
        assert extract_payment_symbols("$1,230 OK OK") == []

    def test_mixed_real_and_false_positives(self):
        """Real late indicators survive while false positives are removed."""
        text = "OK 30 $30 01/30/2026 60 Jan 30"
        result = extract_payment_symbols(text)
        assert result == ["30", "60"]

    def test_empty_text(self):
        assert extract_payment_symbols("") == []

    def test_no_late_symbols(self):
        assert extract_payment_symbols("OK OK OK ND ND") == []

    def test_balance_history_table_no_false_positives(self):
        """Simulates balance history data leaking into the payment section."""
        text = (
            "01/30/2026 $1,530 $30 $60\n"
            "12/30/2025 $1,600 $30 $30\n"
            "11/30/2025 $1,700 $30 $30\n"
            "10/30/2025 $1,800 $30 $30\n"
            "09/30/2025 $1,800 $30 $30\n"
            "08/30/2025 $1,800 $30 $30\n"
            "07/30/2025 $1,800 $30 $30\n"
            "06/30/2025 $1,800 $30 $30"
        )
        assert extract_payment_symbols(text) == []

    def test_month_day_cross_line_not_filtered(self):
        """Month name on one line, '30' on next line should still detect it."""
        text = "Jun\n30\nOK"
        result = extract_payment_symbols(text)
        assert "30" in result


class TestMapScoringModel:
    """map_scoring_model() maps scoring model strings to enum values."""

    def test_fico_8(self):
        assert map_scoring_model("FICO 8", "equifax") == "fico_8"

    def test_vantage_3(self):
        assert map_scoring_model("VantageScore 3.0", "transunion") == "vantage_3"

    def test_vantage_4(self):
        assert map_scoring_model("VantageScore 4.0", "experian") == "vantage_4"

    def test_fico_auto(self):
        assert map_scoring_model("FICO Auto Score 8", "equifax") == "fico_auto_8"

    def test_fico_bankcard(self):
        assert map_scoring_model("FICO Bankcard Score", "experian") == "fico_bankcard_8"

    def test_equifax_default(self):
        assert map_scoring_model("Unknown Model", "equifax") == "fico_8"

    def test_transunion_default(self):
        assert map_scoring_model("Unknown Model", "transunion") == "vantage_3"

    def test_experian_default(self):
        assert map_scoring_model("Unknown Model", "experian") == "fico_8"

    def test_generic_default(self):
        assert map_scoring_model("Unknown", "unknown") == "fico_8"
