# Checklist — nova versão

Use sempre que chegar uma nova entrega do `nape-api`. Fonte espelhada: [`CHECKLIST_NOVA_VERSAO.md`](https://github.com/davidpestilli/central_nape/blob/main/CHECKLIST_NOVA_VERSAO.md).

## 1. Identificação

- [ ] Data de recebimento
- [ ] Branch e commit completo
- [ ] Mensagem do último commit
- [ ] Id local `AAAA-MM-DD_<commit-curto>`

## 2. Estrutura

- [ ] Pasta em `VERSOES/`
- [ ] Subpastas `base` e `ajustado`
- [ ] Cópia limpa em `base`
- [ ] Duplicata para `ajustado`

## 3. Comparação com versão anterior

- [ ] Scripts locais ainda presentes na versão nova
- [ ] `README.md` do bot
- [ ] `config.ini.example` / `config.hml.ini`
- [ ] Fluxo OTP
- [ ] Acesso a banco
- [ ] Azure Key Vault

## 4. Infraestrutura local

- [ ] `iniciar_nape_local.bat` / `.ps1`
- [ ] `parar_nape_local.bat` / `.ps1`
- [ ] `reiniciar_nape_local.bat`
- [ ] `status_nape_local.bat` / `.ps1`
- [ ] Arquivo de config da `base` usado no primeiro início documentado

## 5. Testes mínimos

- [ ] Sobe com um comando (config da `base` + overlay local)
- [ ] Painel abre
- [ ] `/health` → `ok`
- [ ] `/api/worker/status` responde
- [ ] `/api/otp/status` responde
- [ ] Worker em execução
- [ ] OTP aguardando, se aplicável

## 6. Registro

- [ ] `VERSAO.md` criado
- [ ] `MEMORIA_GERAL.md` atualizado
- [ ] `ATIVOS/VERSAO_ATIVA.txt` se virar principal
- [ ] Nota se `ajustado` espelha `base`
- [ ] Decisão de branch / nome / origem no commit da `base`

## 7. Perguntas finais

- [ ] Substituiu a anterior?
- [ ] Houve regressão?
- [ ] Scripts locais válidos sem alterar funcional da `base`?
- [ ] Banco local inalterado?
- [ ] Mudanças ficam só no `ajustado` ou precisam de branch?

## 8. Regra de branch (resumo)

**Criar branch** quando houver correção funcional reutilizável, evolução negocial, homologação própria ou necessidade de rastreabilidade compartilhada.

**Não criar** para config local, scripts de start, caminhos, credenciais ou experimento descartável.

Quando criar:

1. Commit da `base`
2. Diff `base` × `ajustado`
3. Branch da `base`
4. Promover só o que é código permanente
5. Registrar em `VERSAO.md` e `MEMORIA_GERAL.md`

Fluxo na central: [Branching e pull requests](https://github.com/davidpestilli/central_nape/wiki/Branching-e-Pull-Requests).