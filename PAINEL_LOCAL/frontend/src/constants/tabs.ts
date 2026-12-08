export type AppTab =
  | "rotina"
  | "branching"
  | "monitoramento"
  | "regras"
  | "otp"
  | "espelho"
  | "configuracao";

export const tabs: Array<{ id: AppTab; label: string }> = [
  { id: "rotina", label: "Rotina diaria" },
  { id: "branching", label: "Branching" },
  { id: "monitoramento", label: "Monitoramento" },
  { id: "regras", label: "Regras do robo" },
  { id: "otp", label: "OTP local" },
  { id: "espelho", label: "Espelho" },
  { id: "configuracao", label: "Configuracao" },
];
