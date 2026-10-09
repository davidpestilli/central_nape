export type AppTab =
  | "rotina"
  | "branching"
  | "monitoramento"
  | "regras"
  | "otp"
  | "configuracao";

export const tabs: Array<{ id: AppTab; label: string }> = [
  { id: "rotina", label: "Rotina diaria" },
  { id: "branching", label: "Branching" },
  { id: "monitoramento", label: "Monitoramento" },
  { id: "regras", label: "Regras do robo" },
  { id: "otp", label: "OTP local" },
  { id: "configuracao", label: "Configuracao" },
];
