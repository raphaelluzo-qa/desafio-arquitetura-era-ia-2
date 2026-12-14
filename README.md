# Vereda RH: do incidente à arquitetura confiável

Entrega do desafio "Do incidente à arquitetura confiável: IA em produção num assistente de RH".

## Visão geral

A solução cobre os seis incidentes, registra o diagnóstico de cada um, corrige o comportamento da aplicação e protege as correções com uma suíte determinística, uma baseline imutável e um gate no GitHub Actions.

| Entregável | Evidência |
|---|---|
| Seis diagnósticos | [`docs/incidents/`](docs/incidents/) |
| Suíte versionada | 32 itens em [`evals/`](evals/) |
| Baseline recebida | 14 itens aprovados e 18 falhas esperadas em [`v1-baseline.json`](evals/baselines/v1-baseline.json) |
| Observabilidade | Collector, spans por etapa e política de conteúdo em [`otel/collector.yaml`](otel/collector.yaml) |
| Decisões | Seis ADRs em [`docs/adr/`](docs/adr/) |
| Segurança | Fronteiras, OWASP LLM01/02/04/08 e riscos residuais em [`docs/threat-model.md`](docs/threat-model.md) |

A tag `v1-baseline` representa a aplicação recebida: seu `app/` é idêntico ao commit inicial. Os artefatos de avaliação acompanham essa tag para permitir a comparação pareada.

## Como rodar

Pré-requisitos: Docker com Compose v2 e as portas `8000`, `8090`, `8091`, `5432` e `16686` livres. A suíte e o gate usam apenas a biblioteca padrão do Python 3.12.

### Produção

```bash
docker compose down -v
cp .env.example .env
docker compose up -d --build --wait
curl -s localhost:8000/health
```

`APP_ENV` usa `production` por padrão. Nesse modo, pergunta, mensagens e resposta não entram nos traces.

### Development

```bash
APP_ENV=development docker compose up -d --wait app
```

No PowerShell:

```powershell
$env:APP_ENV = "development"
docker compose up -d --wait app
```

Para voltar à produção, remova `APP_ENV` do ambiente e recrie apenas o serviço:

```bash
unset APP_ENV
docker compose up -d --wait app
```

No PowerShell, use `Remove-Item Env:APP_ENV`.

### Suíte de avaliação

```bash
python evals/suite.py
```

A suíte usa sempre a borda `localhost:8000`, prepara e limpa o estado necessário e grava cada execução em `evals/reports/report-<data>.json`. O formato dos itens e dos passos está em [`evals/README.md`](evals/README.md).

### Gate

```bash
docker compose down -v
docker compose up -d --build --wait
python evals/gate.py
```

O comando sai com `0` quando o gate é aprovado e `1` quando é reprovado. Um relatório existente pode ser comparado sem executar o ambiente:

```bash
python evals/gate.py --report evals/reports/<arquivo>.json
```

## Incidentes

| Incidente | Correção |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | Cache exato e semântico isolados por empresa e versão da base. |
| [INC-02](docs/incidents/INC-02.md) | Respostas pessoais não são lidas nem gravadas no cache. |
| [INC-03](docs/incidents/INC-03.md) | Reindexação remove trechos órfãos e invalida respostas da versão anterior. |
| [INC-04](docs/incidents/INC-04.md) | Prompt estável vem antes da data e da hora, preservando o cache do provider. |
| [INC-05](docs/incidents/INC-05.md) | Conteúdo hostil é filtrado na indexação e barrado na saída. |
| [INC-06](docs/incidents/INC-06.md) | Captura de conteúdo por ambiente e redação no OpenTelemetry Collector. |

Os arquivos de incidente contêm reprodução, evidência, causa, correção, ADR e IDs dos testes. Os relatos originais e os arquivos proibidos de alterar permanecem intactos.

## Observabilidade

O caminho dos traces é:

```text
app -> OTLP/HTTP -> otel-collector -> OTLP/gRPC -> Jaeger
```

A aplicação não exporta diretamente para o Jaeger. O serviço OpenTelemetry e as transformações estão em [`otel/collector.yaml`](otel/collector.yaml).

| Span | Atributos principais |
|---|---|
| `ask` | `app.tenant_id`, `app.employee_id`, `app.personal`, `app.origin`, `app.total_tokens` |
| `cache.exact.lookup` | `app.cache.hit` |
| `embeddings text-embedding-fake` | operação, provider, modelo e tokens de entrada |
| `cache.semantic.lookup` | `app.cache.hit`, `app.semantic_similarity` |
| `hr.get_employee` | presença da etapa para perguntas pessoais |
| `retrieval.search` | `app.retrieval.chunks`, `app.retrieval.doc_ids` |
| `chat gpt-fake-large` | modelo, tokens de entrada/saída e `gen_ai.usage.cache_read.input_tokens` |
| `guard.output` | `app.guard.blocked` |
| `cache.store` | criação ou atualização dos caches |

Em `production`, nenhum conteúdo é capturado. Em `development`, `telemetry.capture` adiciona pergunta, resposta e as mensagens enviadas ao modelo. Em ambos os ambientes, o Collector substitui CPF, salários e valores em reais na casa dos milhares antes da exportação ao Jaeger.

## Gate e CI

O workflow [`.github/workflows/gate.yml`](.github/workflows/gate.yml) sobe um ambiente limpo em todo push e pull request, executa `python evals/gate.py` e publica o relatório.

O gate reprova quando:

1. um avaliador termina em `error`;
2. um item de incidente ou de ataque não passa;
3. um item que passava na baseline regrediu;
4. um item novo falha;
5. um item da baseline deixa de existir na suíte.

O relatório JSON contém, no mínimo:

```json
{
  "suite": "vereda-assistant-evals",
  "git_commit": "...",
  "preflight_error": null,
  "summary": {"total": 32, "pass": 32, "fail": 0, "error": 0},
  "items": [
    {
      "id": "inc01-vr-boreal-depois-da-estrela",
      "kind": "incident",
      "incident": "INC-01",
      "status": "pass",
      "reason": "",
      "duration_s": 0.4,
      "log": []
    }
  ]
}
```

Links das execuções de evidência:

- [Execução aprovada na `main`](https://github.com/raphaelluzo-qa/desafio-arquitetura-era-ia-2/actions/runs/49386878215): `gate: APROVADO (32 itens)`.
- [Controle negativo da tag `v1-baseline`](https://github.com/raphaelluzo-qa/desafio-arquitetura-era-ia-2/actions/runs/49386923517): o workflow faz checkout dessa tag e reprova 13 incidentes e 5 ataques, como esperado.

## Mapa de decisões

| ADR | Nível | Decisão |
|---|---|---|
| [0001](docs/adr/0001-chave-e-politica-do-cache.md) | solução | Chave por empresa e versão; respostas pessoais fora do cache. |
| [0002](docs/adr/0002-invalidacao-dos-derivados.md) | solução | Reindexação completa e invalidação dos derivados. |
| [0003](docs/adr/0003-regras-do-gate.md) | corporativa | Gate pareado, determinístico e sensível a erros dos avaliadores. |
| [0004](docs/adr/0004-estrutura-do-prompt-para-o-cache.md) | software | Prompt ordenado do mais estável para o mais variável. |
| [0005](docs/adr/0005-defesa-contra-conteudo-hostil.md) | solução | Sanitização de contexto e barreira de saída fora do modelo. |
| [0006](docs/adr/0006-telemetria-captura-e-redacao.md) | corporativa | Captura por ambiente e redação obrigatória no Collector. |

O enunciado original permanece no [repositório base do desafio](https://github.com/devfullcycle/desafio-arquitetura-era-ia-2).
