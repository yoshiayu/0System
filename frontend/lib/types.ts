export type ProposalGenerateRequest = {
  project_name: string;
  company_name: string;
  product_name: string;
  product_description: string;
  target_customer: string;
  competitors: string[];
  goal: string;
  notes: string;
};

export type CustomerJourneyStep = {
  stage: string;
  customer_action: string;
  touchpoint: string;
  pain_point: string;
  opportunity: string;
};

export type RecommendedAction = {
  title: string;
  reason: string;
  priority: string;
};

export type ProposalGenerateResponse = {
  id?: number | null;
  product_summary: string;
  market_hypothesis: string;
  customer_problem_hypothesis: string;
  persona: string;
  customer_journey: CustomerJourneyStep[];
  recommended_actions: RecommendedAction[];
  proposal_draft: string;
};

export type ProposalHistoryItem = {
  id: number;
  project_name: string;
  company_name: string;
  product_name: string;
  created_at: string;
};

export type ProposalDetail = ProposalGenerateRequest &
  Omit<ProposalGenerateResponse, "id"> & {
    id: number;
    created_at: string;
    updated_at: string;
  };

export type ProposalRecord = ProposalDetail;
