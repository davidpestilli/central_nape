# Começando

Do clone à primeira abertura da central. Se algo falhar, veja [Recriação](https://github.com/davidpestilli/central_nape/wiki/Recriacao) e a seção [Problemas comuns](#problemas-comuns).

## Pré-requisitos

| Requisito | Versão / observação |
|-----------|---------------------|
| **Windows** | Scripts `.bat` / PowerShell, venv Python, integração Office/Azure locais |
| **Python 3.11** | Venvs do `nape-api` e da `PAINEL_LOCAL` |
| **Git** | Clone deste repositório e do `nape-api` (Azure DevOps) |
| **Node.js** | 20+ LTS — frontend React; pode ser instalado pela recriação |
| **VPN** | Quando precisar de MySQL PRD, Key Vault corporativo ou Azure DevOps |
| **Credenciais pessoais** | PAT Azure DevOps (`NAPE_AZDO_PAT`), app Azure (`AZURE_*`) |

> [!IMPORTANT]
> Cada usuário usa **suas** credenciais. O arquivo `.env` na raiz do repositório é local e **não** deve ser commitado.

## Clonar o repositório

```powershell
git clone https://github.com/davidpestilli/central_nape.git
cd central_nape
```

Na máquina de referência o mesmo conteúdo também aparece como pasta `NAPE_LOCAL`.

## Recriar o ambiente (recomendado na primeira vez)

```bat
recriar_ambiente_nape_local.bat
```

Esse fluxo (detalhes em [Recriação](https://github.com/davidpestilli/central_nape/wiki/Recriacao)):

1. Lê `nape_local.config.json` (URL do `nape-api`, `avipe_root_dir`, MySQL local, etc.)
2. Baixa/prepara versão em `VERSOES/` (`base` + `ajustado`)
3. Aplica `RECRIACAO/MODELO_LOCAL` sobre o `ajustado`
4. Prepara `PAINEL_LOCAL` (venv Django + `npm` no frontend)
5. Opcionalmente clona/atualiza `avipe_painel` no caminho configurado
6. Atualiza `ATIVOS/VERSAO_ATIVA.txt` quando apropriado

### `.env` mínimo (raiz do repositório)

```env
NAPE_AZDO_PAT=<seu PAT Azure DevOps>
AZURE_TENANT_ID=<tenant>
AZURE_CLIENT_ID=<app id>
AZURE_CLIENT_SECRET=<secret>
```

A central também aceita `azure_git_credential` como alias do PAT. Variáveis já definidas no processo têm precedência.

## Abrir a central

```bat
abrir_central_nape_react.bat
```

| Serviço | URL padrão |
|---------|------------|
| Interface React | `http://127.0.0.1:5173/` |
| API Django | `http://127.0.0.1:8787/` |

Na primeira abertura, use a aba **Configuração** para cadastrar credenciais Git e Azure se ainda não estiverem no Windows.

## Primeiro dia útil

1. Abrir a central com `abrir_central_nape_react.bat`
2. Conferir **versão ativa** na interface
3. Na aba **Rotina diária**, escolher o **canal** (`main` oficial ou branch de trabalho)
4. Executar a rotina e seguir a recomendação (manter versão, migrar ou preparar nova)
5. **Iniciar** o sistema quando for trabalhar
6. Acompanhar **Monitoramento**, **OTP local** e **AVIPE Painel**

Fluxo completo: [Operação diária](https://github.com/davidpestilli/central_nape/wiki/Operacao-Diaria).

## Verificar atualização do `nape-api`

```bat
verificar_atualizar_nape_local.bat
```

Automatiza comparação com o remoto Azure DevOps e pode criar nova pasta em `VERSOES/` quando houver commit novo no canal configurado.

## Checklist do primeiro uso

- [ ] `recriar_ambiente_nape_local.bat` concluído sem erro crítico
- [ ] `.env` com PAT e Azure preenchido
- [ ] Central React abre em `5173`
- [ ] Versão ativa listada e caminho `ajustado` existe
- [ ] `iniciar_nape_local.bat` da versão ativa sobe painel/worker (quando for usar o bot)
- [ ] `/health` do `nape-api` responde `ok` após iniciar
- [ ] AVIPE Painel responde em `8000` (se integração habilitada)

## Problemas comuns

| Sintoma | Causa provável | Saída |
|---------|----------------|-------|
| `npm` não encontrado | Node fora do PATH | Rodar recriação ou `winget install OpenJS.NodeJS.LTS` |
| Venv inválida após cópia de outra máquina | `pyvenv.cfg` aponta outro usuário | `recriar_ambiente_nape_local.bat` |
| Rotina diária não consulta remoto | PAT ausente ou expirado | Regenerar PAT no Azure DevOps e salvar na Configuração |
| Key Vault / `kv:` falha | RBAC ou cofre errado | Usar `nape-app-kv` local autorizado — ver [Ferramentas e configuração](https://github.com/davidpestilli/central_nape/wiki/Ferramentas-e-Configuracao) |
| AVIPE não encontrado | `avipe_root_dir` incorreto | Ajustar `nape_local.config.json` para o perfil atual |

---

Documentação complementar no repositório: [`README_GERAL.md`](https://github.com/davidpestilli/central_nape/blob/main/README_GERAL.md), [`GUIA_OPERACAO_DIARIA.md`](https://github.com/davidpestilli/central_nape/blob/main/GUIA_OPERACAO_DIARIA.md).