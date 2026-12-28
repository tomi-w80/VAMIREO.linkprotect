export type LinkStatus = "review" | "requested" | "approved" | "blocked";
export type WorkLink = {
  id: string;
  domain: string;
  secure: boolean;
  status: LinkStatus;
  requested_by: string[];
  requested_at: string | null;
  created_at: string;
  expires_at: string;
};
export type Overview = {
  approval_days: { default: number; max: number };
  status: Record<LinkStatus, number>;
  expiring_approvals: number;
  rules: number;
};
export type Decision = {
  id: string;
  domain: string;
  action: "allow" | "deny";
  note: string;
  decided_by: string | null;
  created_at: string;
  expires_at: string | null;
};
export type Rule = {
  host: string;
  domain: string;
  action: "allow" | "deny";
  note: string;
  created_by: string | null;
  created_at: string;
  expires_at: string | null;
};
export const ACTION_STATUS = { allow: "approved", deny: "blocked" } as const;
