export interface Account {
  id: number;
  type: "checking" | "savings" | "credit";
  balance: number;
}

export interface Card {
  id: number;
  type: "credit" | "debit";
  last_four: string;
  status: "active" | "cancelled" | "inactive";
}

export interface Transaction {
  id: number;
  type: "transfer" | "bill_payment" | "beneficiary_transfer";
  amount: number;
  from_account_id: number | null;
  to_account_id: number | null;
  payee: string | null;
  created_at: string;
}

export interface Beneficiary {
  id: number;
  email: string;
  nickname: string | null;
}

export interface Message {
  message: string;
}
