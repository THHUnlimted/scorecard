export interface ScoreSourceDetail {
  id: string;
  name: string;
  url: string;
  scoreType: string;
  bureaus: string[];
  isFree: boolean;
  priceNote: string | null;
  description: string;
}

export const SCORE_SOURCE_DETAILS: ScoreSourceDetail[] = [
  {
    id: "creditwise",
    name: "Capital One CreditWise",
    url: "https://creditwise.capitalone.com",
    scoreType: "VantageScore 3.0",
    bureaus: ["TransUnion"],
    isFree: true,
    priceNote: null,
    description:
      "Free VantageScore 3.0 from TransUnion. No Capital One account required.",
  },
  {
    id: "credit_scorecard",
    name: "Discover Credit Scorecard",
    url: "https://www.discover.com/free-credit-score/",
    scoreType: "FICO 8",
    bureaus: ["Experian"],
    isFree: true,
    priceNote: null,
    description:
      "Free FICO 8 score from Experian. No Discover card required.",
  },
  {
    id: "myfico",
    name: "myFICO",
    url: "https://www.myfico.com",
    scoreType: "Multiple FICO models",
    bureaus: ["Experian", "Equifax", "TransUnion"],
    isFree: false,
    priceNote: "Plans from $29.95/mo",
    description:
      "Official FICO scores from all three bureaus. Multiple score models including FICO 8, 9, and industry-specific scores.",
  },
  {
    id: "credit_karma",
    name: "Credit Karma",
    url: "https://www.creditkarma.com",
    scoreType: "VantageScore 3.0",
    bureaus: ["Equifax", "TransUnion"],
    isFree: true,
    priceNote: null,
    description:
      "Free VantageScore 3.0 from Equifax and TransUnion with weekly updates.",
  },
  {
    id: "experian_app",
    name: "Experian",
    url: "https://www.experian.com/consumer-products/free-credit-score.html",
    scoreType: "FICO 8",
    bureaus: ["Experian"],
    isFree: true,
    priceNote: null,
    description:
      "Free FICO 8 from Experian. Paid tiers add scores from all three bureaus.",
  },
  {
    id: "annualcreditreport",
    name: "AnnualCreditReport.com",
    url: "https://www.annualcreditreport.com",
    scoreType: "Credit reports (no scores)",
    bureaus: ["Experian", "Equifax", "TransUnion"],
    isFree: true,
    priceNote: null,
    description:
      "Free weekly credit reports from all three bureaus. Does not include scores, but useful for reviewing report accuracy.",
  },
];
