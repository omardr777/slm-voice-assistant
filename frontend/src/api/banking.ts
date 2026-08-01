import { apiGet, apiPost } from "./client";
import type { Account, Card, Message, Transaction } from "../types";

export function getAccounts(type?: string): Promise<Account[]> {
  return apiGet<Account[]>("/accounts", { type });
}

export function requestStatement(accountId: number, period: string): Promise<Message> {
  return apiPost<Message>(`/accounts/${accountId}/statement`, { period });
}

export function getCards(type?: string, lastFour?: string): Promise<Card[]> {
  return apiGet<Card[]>("/cards", { type, last_four: lastFour });
}

export function cancelCard(cardId: number, reason?: string): Promise<Card> {
  return apiPost<Card>(`/cards/${cardId}/cancel`, { reason });
}

export function replaceCard(cardId: number): Promise<Card> {
  return apiPost<Card>(`/cards/${cardId}/replace`);
}

export function activateCard(cardId: number): Promise<Card> {
  return apiPost<Card>(`/cards/${cardId}/activate`);
}

export function resetPin(cardId: number): Promise<Message> {
  return apiPost<Message>(`/cards/${cardId}/reset-pin`);
}

export function reportFraud(cardId: number, transactionAmount?: number): Promise<Message> {
  return apiPost<Message>(`/cards/${cardId}/fraud-reports`, {
    transaction_amount: transactionAmount,
  });
}

export interface CreateTransactionInput {
  type: "transfer" | "bill_payment" | "beneficiary_transfer";
  amount: number;
  from_account_id: number;
  to_account_id?: number;
  beneficiary_id?: number;
  payee?: string;
}

export function createTransaction(input: CreateTransactionInput): Promise<Transaction> {
  return apiPost<Transaction>("/transactions", input);
}

export function getTransactions(): Promise<Transaction[]> {
  return apiGet<Transaction[]>("/transactions");
}
