import { apiPost, apiPostForm } from "./client";

export interface Token {
  access_token: string;
  token_type: string;
}

export function register(email: string, password: string): Promise<Token> {
  return apiPost<Token>("/auth/register", { email, password });
}

export function login(email: string, password: string): Promise<Token> {
  return apiPostForm<Token>("/auth/login", { username: email, password });
}
