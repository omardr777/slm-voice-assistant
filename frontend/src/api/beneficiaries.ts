import { apiDelete, apiGet, apiPost } from "./client";
import type { Beneficiary } from "../types";

export function getBeneficiaries(): Promise<Beneficiary[]> {
  return apiGet<Beneficiary[]>("/beneficiaries");
}

export function addBeneficiary(email: string, nickname?: string): Promise<Beneficiary> {
  return apiPost<Beneficiary>("/beneficiaries", { email, nickname });
}

export function removeBeneficiary(id: number): Promise<void> {
  return apiDelete<void>(`/beneficiaries/${id}`);
}
