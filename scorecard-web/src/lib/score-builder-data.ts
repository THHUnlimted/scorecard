/**
 * Static mock data for Score Builder pages.
 * Products, approval criteria, factor thresholds, and percentile data.
 * Will be replaced with real API data when product matching is built.
 */

export interface ApprovalFactor {
  name: string;
  /** Status badge: "Strong" | "Good" | "Fair" | "Weak" */
  status: "Strong" | "Good" | "Fair" | "Weak";
  /** Label for the gauge's data type */
  unit: string;
  /** Minimum of the approval zone on the gauge */
  approvalZoneMin: number;
  /** Maximum of the approval zone on the gauge */
  approvalZoneMax: number;
  /** Overall gauge range min */
  gaugeMin: number;
  /** Overall gauge range max */
  gaugeMax: number;
  /** Percentile out of 100 (how user compares to approved applicants) */
  percentile: number;
  /** Percentile text, e.g. "62% of approved applicants had a lower score" */
  percentileText: string;
}

export interface ProductData {
  id: string;
  brand: string;
  name: string;
  /** Approval level: "Outstanding" | "Very Good" | "Good" | "Fair" */
  approvalLevel: "Outstanding" | "Very Good" | "Good" | "Fair";
  /** Target score for the goal strip */
  targetScore: number;
  /** Scoring model label */
  scoringModel: string;
  /** Tip text for the carousel tip card */
  tip: string;
  /** Offer URL placeholder */
  offerUrl: string;
  /** Approval factors */
  factors: ApprovalFactor[];
}

export const products: Record<string, ProductData> = {
  "capital-one-venture": {
    id: "capital-one-venture",
    brand: "Capital One",
    name: "Venture Rewards",
    approvalLevel: "Very Good",
    targetScore: 740,
    scoringModel: "FICO 8",
    tip: "Paying down your Chase card balance by $500 could improve your approval odds by boosting utilization below 30%.",
    offerUrl: "#",
    factors: [
      {
        name: "FICO Score",
        status: "Good",
        unit: "Score",
        approvalZoneMin: 670,
        approvalZoneMax: 850,
        gaugeMin: 300,
        gaugeMax: 850,
        percentile: 62,
        percentileText: "62% of approved applicants had a lower score",
      },
      {
        name: "Annual Income",
        status: "Strong",
        unit: "Income",
        approvalZoneMin: 35000,
        approvalZoneMax: 250000,
        gaugeMin: 0,
        gaugeMax: 250000,
        percentile: 71,
        percentileText: "71% of approved applicants had a lower income",
      },
      {
        name: "DTI Ratio",
        status: "Good",
        unit: "Ratio",
        approvalZoneMin: 0,
        approvalZoneMax: 40,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: 55,
        percentileText: "55% of approved applicants had a higher DTI",
      },
      {
        name: "Credit Utilization",
        status: "Fair",
        unit: "Utilization",
        approvalZoneMin: 0,
        approvalZoneMax: 30,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: 38,
        percentileText: "38% of approved applicants had lower utilization",
      },
    ],
  },
  "chase-sapphire-preferred": {
    id: "chase-sapphire-preferred",
    brand: "Chase",
    name: "Sapphire Preferred",
    approvalLevel: "Good",
    targetScore: 720,
    scoringModel: "FICO 8",
    tip: "Opening a secured card and keeping utilization under 10% for 6 months could significantly boost your score.",
    offerUrl: "#",
    factors: [
      {
        name: "FICO Score",
        status: "Fair",
        unit: "Score",
        approvalZoneMin: 690,
        approvalZoneMax: 850,
        gaugeMin: 300,
        gaugeMax: 850,
        percentile: 45,
        percentileText: "45% of approved applicants had a lower score",
      },
      {
        name: "Annual Income",
        status: "Good",
        unit: "Income",
        approvalZoneMin: 40000,
        approvalZoneMax: 250000,
        gaugeMin: 0,
        gaugeMax: 250000,
        percentile: 58,
        percentileText: "58% of approved applicants had a lower income",
      },
      {
        name: "DTI Ratio",
        status: "Strong",
        unit: "Ratio",
        approvalZoneMin: 0,
        approvalZoneMax: 35,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: 72,
        percentileText: "72% of approved applicants had a higher DTI",
      },
      {
        name: "Credit Utilization",
        status: "Good",
        unit: "Utilization",
        approvalZoneMin: 0,
        approvalZoneMax: 30,
        gaugeMin: 0,
        gaugeMax: 100,
        percentile: 52,
        percentileText: "52% of approved applicants had lower utilization",
      },
      {
        name: "Account Age",
        status: "Fair",
        unit: "Years",
        approvalZoneMin: 3,
        approvalZoneMax: 30,
        gaugeMin: 0,
        gaugeMax: 30,
        percentile: 35,
        percentileText: "35% of approved applicants had younger accounts",
      },
    ],
  },
};
