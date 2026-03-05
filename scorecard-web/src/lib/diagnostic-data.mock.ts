/**
 * Mock diagnostic report for development / fallback when no real data exists.
 * Matches DiagnosticReportResponse from the backend exactly.
 * user_id "mock" is used by the dashboard to detect mock mode.
 */

import type { DiagnosticReportResponse } from "@/lib/api-client";

export const MOCK_DATA_DISCLAIMER =
  "You're viewing sample data. Connect your accounts to see your personalized diagnostic report.";

export const MOCK_DIAGNOSTIC_REPORT: DiagnosticReportResponse = {
  user_id: "mock",
  factors: [
    {
      factor_name: "credit_utilization",
      weight: 0.3,
      status: "critical",
      contribution_estimate_low: 15,
      contribution_estimate_high: 25,
      specific_items: [
        {
          account_id: "acct-001",
          creditor_name: "Chase Sapphire",
          description: "Utilization at 78% — well above the 30% threshold",
          impact_estimate_low: 10,
          impact_estimate_high: 18,
          recommended_action: "Pay down balance to below 30% of credit limit",
        },
        {
          account_id: "acct-002",
          creditor_name: "Citi Double Cash",
          description: "Utilization at 45% — above recommended level",
          impact_estimate_low: 5,
          impact_estimate_high: 8,
          recommended_action: "Reduce balance by $800 to reach 30% utilization",
        },
      ],
      remediation_estimate_low: 20,
      remediation_estimate_high: 35,
      recommended_action: "Focus on paying down your highest-utilization cards first",
      statistical_framing:
        "78% of consumers with scores above 750 keep utilization below 10%",
      data_source: "community_data",
    },
    {
      factor_name: "payment_history",
      weight: 0.35,
      status: "needs_attention",
      contribution_estimate_low: 8,
      contribution_estimate_high: 12,
      specific_items: [
        {
          account_id: "acct-003",
          creditor_name: "Bank of America",
          description: "1 late payment reported (30 days) in the last 12 months",
          impact_estimate_low: 8,
          impact_estimate_high: 12,
          recommended_action: "Set up autopay to prevent future late payments",
        },
      ],
      remediation_estimate_low: 10,
      remediation_estimate_high: 20,
      recommended_action: "Maintain on-time payments for 12 consecutive months",
      statistical_framing:
        "96% of consumers with 800+ scores have zero late payments in the past 24 months",
      data_source: "community_data",
    },
    {
      factor_name: "credit_age",
      weight: 0.15,
      status: "needs_attention",
      contribution_estimate_low: 3,
      contribution_estimate_high: 6,
      specific_items: [
        {
          account_id: null,
          creditor_name: "Average Account Age",
          description: "Average age of 2.4 years — below the 7-year ideal",
          impact_estimate_low: 3,
          impact_estimate_high: 6,
          recommended_action: "Keep oldest accounts open and avoid opening unnecessary new accounts",
        },
      ],
      remediation_estimate_low: 3,
      remediation_estimate_high: 8,
      recommended_action: "Keep your oldest account open and avoid opening new accounts unnecessarily",
      statistical_framing:
        "The average account age for 750+ scorers is 7.5 years",
      data_source: "community_data",
    },
    {
      factor_name: "credit_mix",
      weight: 0.1,
      status: "good",
      contribution_estimate_low: 0,
      contribution_estimate_high: 2,
      specific_items: [
        {
          account_id: null,
          creditor_name: "Account Types",
          description: "3 revolving + 1 installment account — healthy mix",
          impact_estimate_low: 0,
          impact_estimate_high: 2,
          recommended_action: "No action needed — maintain your current account diversity",
        },
      ],
      remediation_estimate_low: 0,
      remediation_estimate_high: 3,
      recommended_action: "Your credit mix is healthy — no changes needed",
      statistical_framing:
        "Most consumers with excellent scores have 3+ account types",
      data_source: "community_data",
    },
    {
      factor_name: "inquiries",
      weight: 0.1,
      status: "good",
      contribution_estimate_low: 0,
      contribution_estimate_high: 1,
      specific_items: [
        {
          account_id: null,
          creditor_name: "Hard Inquiries",
          description: "1 inquiry in the last 12 months — well within safe range",
          impact_estimate_low: 0,
          impact_estimate_high: 1,
          recommended_action: "Continue to limit new credit applications",
        },
      ],
      remediation_estimate_low: 0,
      remediation_estimate_high: 2,
      recommended_action: "Limit hard inquiries to maintain your score",
      statistical_framing:
        "Consumers with 0-2 inquiries average 30 points higher than those with 6+",
      data_source: "community_data",
    },
  ],
  primary_drag_factor: "credit_utilization",
  overall_score_potential: 95,
  ranked_actions: [
    "Pay down Chase Sapphire balance to below 30% utilization",
    "Set up autopay on Bank of America to prevent future late payments",
    "Keep oldest accounts open to build credit age",
  ],
  generated_at: "2025-12-01T10:00:00Z",
  expires_at: "2025-12-08T10:00:00Z",
};
