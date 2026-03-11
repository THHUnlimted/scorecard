export interface BureauFilingResource {
  bureau: string;
  displayName: string;
  onlinePortalUrl: string;
  mailingAddress: string;
}

export const BUREAU_RESOURCES: BureauFilingResource[] = [
  {
    bureau: "experian",
    displayName: "Experian",
    onlinePortalUrl: "https://www.experian.com/disputes/main.html",
    mailingAddress:
      "Experian, P.O. Box 4500, Allen, TX 75013",
  },
  {
    bureau: "equifax",
    displayName: "Equifax",
    onlinePortalUrl: "https://www.equifax.com/personal/disputes/",
    mailingAddress:
      "Equifax Information Services LLC, P.O. Box 740256, Atlanta, GA 30374-0256",
  },
  {
    bureau: "transunion",
    displayName: "TransUnion",
    onlinePortalUrl:
      "https://www.transunion.com/credit-disputes/dispute-your-credit",
    mailingAddress:
      "TransUnion LLC, Consumer Dispute Center, P.O. Box 2000, Chester, PA 19016",
  },
];

export function getBureauResource(
  bureau: string
): BureauFilingResource | undefined {
  return BUREAU_RESOURCES.find(
    (r) => r.bureau.toLowerCase() === bureau.toLowerCase()
  );
}
