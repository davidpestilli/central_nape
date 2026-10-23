# Reformulação UX — Central Operacional NAPE

Documento de referência para implementação incremental da nova interface da Central Operacional NAPE.

**Stack:** React 18 + Vite + TypeScript + Tailwind CSS  
**Arquivo principal (legado):** `src/App.tsx` — será fatiado em fases  
**Resolução alvo:** 1366×768 sem scroll de página; scroll interno apenas em listas/logs

---

## Objetivos

1. Organização visual clara — uma ação primária por zona
2. Intuitividade — fluxos lineares, status sempre visível
3. Viewport fixo — shell `100vh`, conteúdo com scroll interno controlado
4. Paleta moderna — neutros frios (slate), accent teal, sans-serif Inter

---

## Diagnóstico (estado anterior)

| Problema | Impacto |
|----------|---------|
| 5+ blocos empilhados na Rotina | Scroll vertical excessivo |
| Teaser de Branching na Rotina | Redundância com aba dedicada |
| Branching em 3 “andares” | Formulário, ações e diff distantes |
| Monitor sem altura fixa (eventos/resumo) | Quebra viewport |
| Botões `min-w-[270px]` | Overflow em telas menores |
| Feedback inline | Empurra layout após cada ação |
| Tudo em `App.tsx` (~1576 linhas) | Difícil manter e evoluir |

---

## Arquitetura alvo

```
App
└── AppShell (h-screen, overflow-hidden)
    ├── Sidebar (240px, nav compacta)
    └── main (flex-col, min-h-0)
        ├── StatusBar (48px — App, Worker, Versão, Branch, link Monitor)
        ├── TabContent (flex-1, min-h-0, overflow-y-auto)
        └── Toast (fixed, canto inferior direito)
```

### Estrutura de pastas (meta final)

```
src/
  components/
    shell/
      AppShell.tsx
      Sidebar.tsx
      StatusBar.tsx
    ui/
      Toast.tsx
      ActionButton.tsx
      StatusPill.tsx
      Stepper.tsx
    tabs/
      RotinaTab.tsx
      BranchingTab.tsx
      MonitorTab.tsx
      RulesTab.tsx
      OtpTab.tsx
      ConfigTab.tsx
  constants/
    tabs.ts
  docs/
    UX_REFORMULACAO.md   ← este arquivo
```

---

## Design tokens

| Token | Hex | Uso |
|-------|-----|-----|
| `shell` | `#f8fafc` | Fundo da página |
| `panel` | `#ffffff` | Cards |
| `ink` | `#0f172a` | Texto principal |
| `muted` | `#64748b` | Texto secundário |
| `accent` | `#0d9488` | Ações primárias |
| `accentSoft` | `#ccfbf1` | Sucesso / ok |
| `blue` | `#2563eb` | Gradiente secundário |
| `amber` / `amberSoft` | `#f59e0b` / `#fef3c7` | Alertas |
| `danger` / `dangerSoft` | `#dc2626` / `#fee2e2` | Erros |
| `line` | `#e2e8f0` | Bordas |

**Tipografia:** Inter (UI), Consolas (logs)  
**Raio:** `rounded-xl` (16px) para cards; `rounded-full` para botões pill

---

## Fase 1 — Fundação ✅ (implementada)

**Escopo**

- [x] Shell `h-screen overflow-hidden` via `AppShell`
- [x] `StatusBar` global (App, Worker, Versão, Branch, atalho Monitor)
- [x] Tokens de cor atualizados em `tailwind.config.js`
- [x] Fonte Inter via Google Fonts
- [x] `Toast` flutuante substituindo feedback inline (Rotina e Branching)
- [x] Sidebar extraída para componente reutilizável

**Arquivos criados/alterados**

- `src/components/shell/AppShell.tsx`
- `src/components/shell/Sidebar.tsx`
- `src/components/shell/StatusBar.tsx`
- `src/components/ui/Toast.tsx`
- `tailwind.config.js`, `styles.css`, `index.html`
- `src/App.tsx` — integração do shell

**Critérios de aceite Fase 1**

- [x] Página não cresce além de `100vh` no shell (scroll só na área de conteúdo)
- [x] StatusBar visível em todas as abas
- [x] Ações exibem toast por 6s sem deslocar layout
- [x] Build TypeScript sem erros (`npm run build`)

---

## Fase 2 — Rotina Diária ✅ (implementada)

**Escopo**

- [x] Grid 2×2 compacto (~680px de altura útil)
- [x] Remover seção “Estado atual” (coberta pela StatusBar)
- [x] Remover teaser Branching (link na StatusBar — branch clicável)
- [x] Accordion “Modo avançado” para seleção de versão
- [x] Cenário do dia como banner horizontal fino (~80px)
- [x] Botões sem `min-w-[270px]` — usar flex-wrap responsivo

**Arquivos criados/alterados**

- `src/components/tabs/RotinaTab.tsx`
- `src/components/ui/ActionButton.tsx` (extraído de App.tsx)
- `src/components/shell/StatusBar.tsx` — branch clicável → aba Branching
- `src/App.tsx` — integração RotinaTab

**Layout alvo**

```
┌─────────────────────────────────────────────────────────┐
│ STATUS BAR                                               │
├──────────────────────────┬──────────────────────────────┤
│ CENÁRIO DO DIA           │ AÇÕES RÁPIDAS                 │
│ título + 1 linha         │ [Executar] [Iniciar] [Parar]  │
│                          │ Canal: [select]               │
├──────────────────────────┼──────────────────────────────┤
│ VERSÃO ATIVA             │ BRANCH DE TRABALHO            │
│ path + badge             │ input + [Salvar] + checkbox   │
│ ▼ Modo avançado          │                               │
└──────────────────────────┴──────────────────────────────┘
```

**Arquivo:** extrair para `src/components/tabs/RotinaTab.tsx`

---

## Fase 3 — Branching ✅ (implementada)

**Escopo**

- [x] Stepper horizontal (6 etapas derivadas de `branch_flow.status` e `pushed_at`)
- [x] Layout 2 colunas: esquerda = etapa/ações; direita = Diff | Homologação
- [x] Agrupar botões por fase (Preparar, Executar, Validar, Publicar)
- [x] Tooltips em botões desabilitados (`TooltipButton` + `title`)
- [x] Scroll interno na lista de diff e checklist
- [x] Campo **Motivo** integrado ao commit remoto (assunto `tipo: nome-curto`, corpo = motivo), visivel no Azure DevOps apos push
- [x] **Etapa 6 — Pull request**: destino `main` / `dev` / ambos, titulo e descricao em branco na UI, revisores fixos, criacao via REST Azure DevOps apos push

**Arquivos criados/alterados**

- `src/components/tabs/BranchingTab.tsx`
- `src/components/tabs/branchingSteps.ts`
- `src/components/ui/Stepper.tsx`
- `src/components/ui/TooltipButton.tsx`
- `src/components/ui/Field.tsx`
- `src/App.tsx` — integração BranchingTab

**Stepper**

```
① Planejar → ② Criar → ③ Subir/Validar → ④ Revisar diff → ⑤ Push → ⑥ Pull request
```

**Etapa 6 (detalhe operacional)**

- Habilitada somente apos `pushed_at` registrado.
- Checkboxes independentes para `main` e `dev` (publicacao dupla no mesmo clique).
- Campos **Titulo** (obrigatorio) e **Descricao** (textarea) sem pre-preenchimento automatico a partir do motivo — pensados para redacao manual ou assistida por agente.
- Revisores exibidos como chips fixos: `plucena@tjsp.jus.br`, `ksilva2@tjsp.jus.br`, `fesouza@tjsp.jus.br`.
- Acao `criar_pull_request_branch_local`; links salvos em `branch_flow.pull_requests`.

---

## Fase 4 — Monitor ✅ (implementada)

**Escopo**

- [x] Toolbar unificada: subtabs + filtro + botão “Atualizar agora”
- [x] Área de conteúdo `flex-1 min-h-0` com scroll interno
- [x] Auto-scroll para última linha no live/métricas (como legado Django)
- [x] Limpar filtro ao trocar sub-aba (placeholder contextual por aba)
- [x] Rodapé: última atualização · N linhas · auto-refresh 5s

**Arquivos criados/alterados**

- `src/components/tabs/MonitorTab.tsx`
- `src/App.tsx` — integração MonitorTab, polling 5s mantido no App

---

## Fase 5 — Polimento ✅ (implementada)

- [x] Sidebar colapsável em tablet/mobile (drawer + botão ☰ na StatusBar)
- [x] Focus visible global e aria aprimorado nos steppers
- [x] Contraste WCAG AA — `muted` ajustado para `#475569` (slate-600)
- [x] Sincronização de aba com URL (`?tab=rotina`) + suporte a `popstate`

**Arquivos criados/alterados**

- `src/utils/tabRouting.ts`
- `src/components/shell/AppShell.tsx` — drawer, Escape para fechar
- `src/components/shell/Sidebar.tsx` — overlay responsivo
- `src/components/shell/StatusBar.tsx` — botão menu mobile
- `src/components/ui/Stepper.tsx` — aria-live, aria-valuenow
- `src/styles.css` — focus-visible global, `.sr-only`
- `tailwind.config.js` — token `muted` mais escuro
- `src/App.tsx` — roteamento por query string

---

## Fase 6 — Organização das abas e fluxos do robô ✅ (implementada)

### Navegação e escopo das abas

- Removidas da navegação e da renderização as abas **Documentos** e **AVIPE painel**.
- Mantidas como abas principais **Rotina diária**, **Branching**, **Monitoramento**, **Regras do robô**, **OTP local** e **Configuração**.
- Monitoramento foi simplificado para as subtabs **Live** e **Métricas**; **Eventos** e **Resumo** foram removidas.
- Regras do robô abre diretamente em **Fluxos e controles**. As seções **Visão geral** e **Regras por site** foram removidas; **Testes validados** foi mantida como seção vazia, sem conteúdo antigo.
- As alterações removem somente superfícies da interface; não representam remoção dos recursos correspondentes do backend.

### Extração e reorganização de OTP local e Configuração

- **OTP local** foi extraída para `OtpTab.tsx`, mantendo a URL, a ação para iniciar o serviço/navegador, o atalho para abrir em nova guia e a pré-visualização local em `iframe`.
- **Configuração** foi extraída para `ConfigTab.tsx`, mantendo o estado do `config.ini`, a ativação de sites, credenciais por site e os formulários de credenciais Git/Azure.
- As telas reutilizam os componentes e tokens de UI já adotados nas abas Rotina diária, Branching e Monitoramento, e preservam as ações integradas ao `App.tsx`.

### Fluxogramas operacionais

- A seção principal de Regras do robô foi substituída por diagramas interativos implementados com `@xyflow/react`.
- Há dois modos independentes: **Endereços** e **Óbitos**. Nós registram a operação, um resumo, detalhes e referências ao código que fundamenta a etapa.
- O canvas oferece navegação, zoom, minimapa e controles; selecionar um nó atualiza seu inspetor de detalhes.
- Em telas largas, canvas e inspetor ficam lado a lado, com rolagem independente no inspetor. Em telas estreitas, os detalhes são uma gaveta recolhível sobre o canvas, inicialmente fechada para preservar a área de navegação.
- Todas as conexões exibem ponta de seta para indicar o sentido da transição. Rótulos identificam os resultados de decisões e exceções relevantes.

### Fluxo de Endereços em Mermaid

Representação textual do fluxo operacional exibido no modo **Endereços**. O fluxo principal segue um eixo vertical; as decisões abrem ramos curtos, enquanto as exceções de inconsistência e reprocessamento permanecem visualmente secundárias. O ramo sem novas partes verifica PDFs pendentes e converge para a unificação ou o fechamento do ciclo.

```mermaid
flowchart TD
    start(["Worker de endereços<br/>main.py · modo padrão"])
    renajud["Pré-login RENAJUD<br/>quando habilitado"]
    pause["Aguardar worker liberado<br/>início de cada ciclo"]
    cycle["Iniciar auditoria e conexões"]
    read["Ler processos do localizador<br/>eProc + metadados"]
    hasParts{"Há partes para processar?"}
    pendingCheck{"Há PDFs pendentes?"}
    reminder{"Lembrete nape_pe aplicável?"}
    reminderParts["Validar partes indicadas<br/>separar inconsistências"]
    passiveParts["Selecionar polo passivo<br/>deduplicar documentos"]
    queue["Validar, deduplicar e limitar<br/>combinar novas partes e pendências"]
    sites["Montar bases habilitadas<br/>config.ini"]
    search["Consultar cada parte nas bases<br/>registrar resultados e falhas"]
    errors["Classificar erros por processo<br/>certidão de erro ou localizador de erro"]
    breaker{"A rodada pode ser unificada?"}
    discard["Desfazer rodada e reprocessar<br/>manter partes disponíveis"]
    unify["Unificar certificados por processo<br/>gerar PDF pesquisado"]
    attached{"Este mesmo PDF já foi juntado?"}
    petition["Peticionar documento no eProc"]
    petitionResult{"Peticionamento concluído?"}
    petitionPending["Manter PDF pendente<br/>para nova tentativa"]
    finish["Confirmar estado<br/>fechar ciclo e auditoria"]
    wait["Aguardar intervalo configurado"]

    start --> renajud --> pause --> cycle --> read --> hasParts
    hasParts -->|Sim| reminder
    hasParts -->|Não| pendingCheck
    pendingCheck -->|Sim · unificar PDFs| unify
    pendingCheck -->|Não| finish
    reminder -->|Sim| reminderParts
    reminder -->|Não| passiveParts
    reminderParts -->|Válidas| queue
    reminderParts -->|Inconsistente| errors
    passiveParts --> queue
    queue --> sites --> search --> errors --> breaker
    breaker -->|Não| discard --> wait
    breaker -->|Sim| unify
    unify --> attached
    attached -->|Sim| finish
    attached -->|Não| petition --> petitionResult
    petitionResult -->|Sim| finish
    petitionResult -->|Não| petitionPending --> finish
    finish --> wait
    wait -->|Novo ciclo| pause
```

### Descrição textual do fluxo de Endereços

1. **Inicialização:** o worker carrega a configuração e prepara o controlador, a auditoria e os controles operacionais. Se o RENAJUD estiver habilitado, tenta autenticar antes do primeiro ciclo; se for necessária interação, aguarda a conclusão do OTP.
2. **Abertura do ciclo:** o worker respeita o controle de pausa e, quando liberado, abre um ciclo de auditoria antes de conectar aos bancos. Em seguida, lê do localizador os processos e as partes, junto com os metadados da inclusão.
3. **Verificação de partes:** se houver partes novas para processar, verifica se há um lembrete `nape_pe` aplicável. Com lembrete, valida e seleciona as partes indicadas; sem lembrete válido, aplica a seleção padrão do polo passivo. As inconsistências encontradas seguem para classificação de erro, em vez de serem tratadas como consultas comuns.
4. **Preparação das consultas:** combina as novas partes com pendências retomadas, normaliza e deduplica documentos, consulta os caches e respeita os limites de lote. Depois monta a lista de bases habilitadas na configuração. Para CNPJ, ignora as fontes que não consultam pessoas jurídicas.
5. **Pesquisa e tratamento de erros:** consulta sequencialmente cada parte nas fontes selecionadas e registra resultados, ausências e falhas. Depois classifica erros por processo; conforme o caso, eles podem gerar certidão de erro ou seguir para o localizador de erro.
6. **Decisão de unificação:** avalia se a rodada pode ser unificada. A rodada segue quando alguma fonte consultada fica abaixo do limite de 50% de erro ou quando não há pesquisa aplicável. Se todas as fontes consultadas atingirem ou ultrapassarem esse limite, o processamento é desfeito, as partes ficam disponíveis para nova tentativa e o ciclo aguarda o intervalo antes de reiniciar.
7. **Unificação e juntada:** quando a rodada pode prosseguir, agrupa as certidões em PDFs por processo. Antes de peticionar, verifica no eProc se aquele mesmo documento já foi juntado. Se já estiver juntado, não repete a juntada; se ainda não estiver, envia o PDF pelo serviço de peticionamento. Falhas de peticionamento mantêm o arquivo pendente para nova tentativa.
8. **Fechamento:** confirma o estado das pesquisas e das juntadas, atualiza a telemetria quando habilitada e fecha a auditoria do ciclo.
9. **Ciclo sem partes novas:** mesmo sem partes novas, o worker ainda procura PDFs pendentes de ciclos anteriores para unificar e peticionar. Ao terminar, aguarda o intervalo configurado e volta a verificar o localizador.

O diagrama resume etapas e decisões do fluxo; detalhes de cache, tentativas, regras por tipo de documento, limites de lote e tratamento de falhas permanecem descritos nos nós e no código-fonte referenciado pelo painel.

## Fase 7 — Fluxogramas por versão de código (Supabase) ✅ (implementada)

### Persistência e escopo

- Cada fluxograma publicado pertence a uma **`version_id`** (`VERSOES/…`) e a um **`flow_key`** (`enderecos` | `obitos`).
- **Definição** (fases, nós, arestas) vem de importação JSON (IA externa) + **Publicar**.
- **Layout** (arrastes, rótulos, conexões editadas) grava no Supabase só com **Salvar**; controle por **`revision`**.
- Rascunho não salvo fica em `localStorage`; ao reabrir, o usuário escolhe restaurar ou usar o layout remoto.
- Seletor na aba lista apenas fluxos **publicados**; rascunhos são geridos na faixa **Novo fluxograma (IA externa)**.
- Modal **Como criar?** explica cadastro → pacote IA → importar → publicar → layout opcional.

### Operação e documentação

- Backend: rotas `/api/fluxo/documentos/…` (ver `PAINEL_LOCAL/docs/FLUXOGRAMAS_VERSIONADOS.md`).
- Variáveis: `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` no `.env` da raiz do repositório.
- Seed baseline: `manage.py seed_fluxogramas` (versão `2026-10-07_6951eeb`).
- APIs legadas `/api/fluxo/layout/` mantidas; a aba Regras usa o modelo versionado.

### Ajustes de legibilidade e roteamento

- O modo Endereços foi reorganizado com eixo principal vertical e ramificações laterais para lembrete, seleção padrão, PDFs pendentes e reprocessamento.
- A decisão sem partes novas separa a verificação de PDFs pendentes: havendo arquivos, segue para unificação; sem arquivos, fecha o ciclo. Ambos os caminhos retornam à espera normal.
- Partes inconsistentes do lembrete seguem para classificação de erro, em vez de entrarem na fila de consultas.
- A decisão **A rodada pode ser unificada?** recebeu destaque visual; **Não** desfaz a rodada, mantém as partes disponíveis e aguarda o próximo ciclo.
- A juntada agora distingue documento já existente, peticionamento concluído e falha controlada com PDF pendente. Os caminhos convergem no fechamento sem sugerir que uma falha individual encerre o worker.
- O retorno de **Aguardar intervalo** a **Aguardar worker liberado** identifica o início de cada novo ciclo. A aresta de ciclo tem estilo próprio, distinto das conexões tracejadas de exceção e reprocessamento.
- O modo Óbitos mantém o layout e as rotas próprios; estas mudanças não alteram a lógica do worker.

**Arquivos criados/alterados**

- `src/constants/tabs.ts` — abas disponíveis na navegação.
- `src/components/tabs/MonitorTab.tsx` — subtabs Live e Métricas.
- `src/components/tabs/RulesTab.tsx` — diagramas, nós, conexões, inspetor e layout responsivo.
- `src/components/tabs/OtpTab.tsx` — tela OTP local extraída.
- `src/components/tabs/ConfigTab.tsx` — tela Configuração extraída.
- `src/App.tsx` — integração das telas e remoção das renderizações antigas.
- `package.json` e `package-lock.json` — dependência `@xyflow/react`.

**Validação registrada**

- `npm run build` executado no frontend após as alterações do diagrama; TypeScript e Vite concluíram sem erros.
- Diagnósticos do editor para `RulesTab.tsx` sem erros.

---

## Critérios de aceite finais

| Critério | Validação |
|----------|-----------|
| Sem scroll de página | 1366×768 e 1920×1080: shell = viewport |
| Ação primária visível | “Executar rotina” sempre no viewport (Rotina) |
| Fluxo Branching claro | Etapa atual identificável em < 2s |
| Monitor útil | Últimas linhas visíveis após refresh |
| Feedback estável | Toast overlay, layout não salta |
| Consistência | Mesmos tokens e padrões visuais em todas as abas |

---

## Referências no código

- Tipos: `src/types.ts` — `DailyStatus`, `BranchFlowState`, `MonitorData`, `ActionFeedback`
- API: `src/api.ts` — `fetchHomeContext`, `fetchMonitorData`, `executeAction`
- Legado Django: `Legado/Frontend_Django/templates/painel/home.html`

---

## Histórico

| Data | Fase | Notas |
|------|------|-------|
| 2026-09-20 | Plano inicial | Diagnóstico e proposta UX |
| 2026-09-20 | Fase 1 | Shell, StatusBar, tokens, Toast |
| 2026-09-20 | Fase 2 | RotinaTab compacto 2×2, accordion, ActionButton |
| 2026-09-20 | Fase 3 | BranchingTab, stepper, TooltipButton, sub-abas Diff/Homologacao |
| 2026-09-20 | Fase 4 | MonitorTab, toolbar, auto-scroll, rodape operacional |
| 2026-09-20 | Fase 5 | Drawer mobile, URL ?tab=, focus-visible, contraste |
| 2026-10-08 | Fase 6 | Navegacao simplificada, telas OTP/Configuracao extraidas e fluxogramas Enderecos/Obitos com setas, inspetor responsivo e rotas reorganizadas |
| 2026-10-23 | Fase 7 | Fluxogramas versionados no Supabase, cadastro/import/publicar via IA externa, Salvar layout com revision, modal Como criar? |
| 2026-10-23 | Branching | Motivo do planejamento passa a compor o corpo da mensagem do commit enviado ao repositorio remoto |
| 2026-10-23 | Branching | Etapa 6 Pull request: destino main/dev/ambos, titulo e descricao livres, revisores fixos, API Azure DevOps |
