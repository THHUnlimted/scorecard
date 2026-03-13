"use client";

import { useLatestScores } from "@/hooks/use-scores";
import { useDiagnostic } from "@/hooks/use-diagnostic";
import { useAccounts } from "@/hooks/use-accounts";
import { useNotifications } from "@/hooks/use-notifications";
import { useDisputeList } from "@/hooks/use-disputes";
import { usePaths } from "@/hooks/use-paths";
import {
  AccountHeader,
  CreditBuilderSummary,
  DiagnosticVortex,
  CreditFactorsSection,
  UtilizationSection,
  RecentAlertsSection,
  ReportUpload,
  AddAccountCard,
  AccountSection,
} from "@/components/profile";

export default function ProfilePage() {
  const scores = useLatestScores();
  const diagnostic = useDiagnostic();
  const accounts = useAccounts();
  const notifications = useNotifications({ limit: 3 });
  const disputes = useDisputeList();
  const paths = usePaths("active");

  const currentScore = scores.data?.scores?.[0]?.score_value ?? null;
  const scorePotential = diagnostic.data?.overall_score_potential ?? null;
  const factors = diagnostic.data?.factors ?? [];
  const accountList = accounts.data?.accounts ?? [];
  const notificationList = notifications.data?.notifications ?? [];
  const disputeList = disputes.data?.disputes ?? [];
  const pathSteps = paths.data?.paths?.[0]?.steps ?? [];

  return (
    <div className="mx-auto max-w-2xl px-4 pt-8 pb-24 space-y-6">
      <AccountHeader />
      <ReportUpload />
      <AddAccountCard />
      <div className="h-2" />
      <CreditBuilderSummary
        disputes={disputeList}
        pathSteps={pathSteps}
        isLoading={disputes.isLoading || paths.isLoading}
      />
      <DiagnosticVortex
        currentScore={currentScore}
        scorePotential={scorePotential}
        isLoading={scores.isLoading || diagnostic.isLoading}
      />
      <CreditFactorsSection
        factors={factors}
        isLoading={diagnostic.isLoading}
      />
      <UtilizationSection
        accounts={accountList}
        isLoading={accounts.isLoading}
      />
      <RecentAlertsSection
        notifications={notificationList}
        isLoading={notifications.isLoading}
      />
      <AccountSection />
    </div>
  );
}
