# Gestão de Pessoas (RH) — API REST

Projeto Final de Desenvolvimento Web 2 (BSI). Aplicação para cadastrar departamentos,
cargos e colaboradores e controlar solicitações de férias.

🔗 **Aplicação publicada:** https://gestao-pessoas-api-two.vercel.app/

| Link | O que é |
|---|---|
| [Aplicação (frontend)](https://gestao-pessoas-api-two.vercel.app/) | Interface para usar o sistema |
| [Swagger](https://gestao-pessoas-api-two.vercel.app/api/docs/) | Documentação interativa da API |
| [Redoc](https://gestao-pessoas-api-two.vercel.app/api/redoc/) | Documentação da API em leitura |

Para entrar, use o usuário de demonstração da [seção 2](#2-instalação-e-execução).

**Stack:** Django, Django REST Framework, django-filter, drf-spectacular, SQLite (local)
ou PostgreSQL (produção, via [Neon](https://neon.tech)), gerenciado com `uv`.
Interface gráfica simples. Publicado na [Vercel](https://vercel.com); passo a passo na
[seção 9](#9-publicação-vercel--neon).

---

## 1. Domínio, entidades e regras

### Entidades

```text
Departamento 1 ──< Colaborador >── 1 Cargo
                        │
                        └──< SolicitacaoFerias >── 0..1 User (quem avaliou)
```

| Model | Campos principais | Observações |
|---|---|---|
| `Departamento` | nome, sigla, descricao, limite_ferias_simultaneas | nome e sigla únicos |
| `Cargo` | nome, nivel, salario_minimo, salario_maximo | nivel: `JUNIOR`, `PLENO`, `SENIOR`, `GESTAO` |
| `Colaborador` | nome, email, departamento, cargo, salario, carga_horaria_semanal, data_admissao, ativo | e-mail único |
| `SolicitacaoFerias` | colaborador, data_inicio, data_fim, status, observacao, criado_em, avaliado_por, avaliado_em | status: `PENDENTE`, `APROVADA`, `REJEITADA`, `CANCELADA` |

As chaves estrangeiras de negócio usam `PROTECT`: não se apaga um registro em uso (`409`).

### Regras de negócio

Férias (`rh/regras.py`):

1. Colaborador **inativo** não pode tirar férias.
2. A data final não pode ser anterior à inicial; o período tem de **5 a 30 dias** (contando início e fim).
3. Só depois de **12 meses** de admissão (período aquisitivo).
4. O pedido exige **30 dias de antecedência**.
5. O mesmo colaborador não pode ter períodos sobrepostos.
6. **Saldo:** no máximo 30 dias por ano (ano da data inicial), somando pendentes e aprovadas.
7. **Conflito no departamento:** em nenhum dia o número de colegas com férias aprovadas
   pode ultrapassar o `limite_ferias_simultaneas`.

Na aprovação, as regras 1, 2, 3, 5, 6 e 7 são verificadas de novo. A antecedência vale
só para criar/editar o pedido, mas não se aprova um período que já começou.

Cadastro:

- O salário do colaborador precisa estar na faixa do cargo, e a faixa não pode ser
  alterada deixando alguém de fora.
- O nome do cargo precisa de pelo menos 3 caracteres.
- A sigla do departamento aceita apenas letras e números.
- Carga horária de 1 a 44 horas semanais; admissão não pode ser futura.

### Ciclo de uma solicitação

```text
PENDENTE ──aprovar──> APROVADA ──cancelar (antes de começar)──> CANCELADA
    ├─────rejeitar──> REJEITADA
    └─────cancelar──> CANCELADA
```

Só `PENDENTE` pode ser editada. `APROVADA` não pode ser excluída.

> **Simplificações:** o modelo é didático, inspirado na CLT, mas não a reproduz
> (não trata fracionamento em até 3 períodos, abono, faltas nem vencimento de períodos).

---

## 2. Instalação e execução

Pré-requisito: [`uv`](https://docs.astral.sh/uv/) (ele instala o Python 3.14 se precisar).
Execute na pasta do projeto:

```bash
uv sync                            # cria o ambiente e instala as dependências
uv run python manage.py migrate    # cria o banco SQLite (db.sqlite3)
uv run python manage.py seed       # usuário de teste e dados de demonstração
uv run python manage.py runserver
```

| Endereço | O que é |
|---|---|
| http://127.0.0.1:8000/ | Frontend |
| http://127.0.0.1:8000/api/docs/ | Swagger |
| http://127.0.0.1:8000/api/redoc/ | Redoc |
| http://127.0.0.1:8000/admin/ | Django Admin |

**Credenciais de teste** (públicas, só para demonstração local):
usuário `rh_admin`, senha `rh-demo-2026`. Esse usuário também acessa o Admin.

**Banco:** localmente os dados ficam em `db.sqlite3` e continuam lá após reiniciar o
servidor. Para recomeçar, apague o arquivo e rode `migrate` e `seed` novamente. O `seed`
não altera um banco que já tem departamentos. Se a variável de ambiente `DATABASE_URL`
estiver definida, o projeto usa esse banco (PostgreSQL) em vez do SQLite; é assim que
funciona em produção ([seção 9](#9-publicação-vercel--neon)).

**Testes:** `uv run python manage.py test rh`

---

## 3. Autenticação

Autenticação por token (`TokenAuthentication` do DRF).

| Acesso | Endpoints |
|---|---|
| Público | `GET` de `/api/departamentos/` e `/api/cargos/`; login; documentação |
| Exige login | escrita em departamentos e cargos; tudo em colaboradores e férias (há dados de salário) |

Qualquer usuário autenticado tem as mesmas permissões (não há perfis).

```bash
curl -X POST http://127.0.0.1:8000/api/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"username":"rh_admin","password":"rh-demo-2026"}'
# {"token":"<seu-token>"}

curl http://127.0.0.1:8000/api/auth/me/ -H "Authorization: Token <seu-token>"
# {"id":1,"username":"rh_admin"}
```

No Swagger: **Authorize** → campo `tokenAuth` → digite `Token <seu-token>`.

---

## 4. Documentação da API

JSON na entrada e na saída. As URLs terminam com `/`.

### Endpoints

Para `departamentos`, `cargos`, `colaboradores` e `ferias`:

| Método | Rota | Ação | Sucesso |
|---|---|---|---|
| GET | `/api/<recurso>/` | listar | 200 |
| POST | `/api/<recurso>/` | criar | 201 |
| GET | `/api/<recurso>/{id}/` | detalhar | 200 |
| PUT | `/api/<recurso>/{id}/` | atualização **completa** | 200 |
| PATCH | `/api/<recurso>/{id}/` | atualização parcial (padrão da `ModelViewSet`) | 200 |
| DELETE | `/api/<recurso>/{id}/` | excluir | 204 |

Outras rotas:

| Método | Rota | Ação |
|---|---|---|
| POST | `/api/ferias/{id}/aprovar/` | aprovar (sem corpo) |
| POST | `/api/ferias/{id}/rejeitar/` | rejeitar (sem corpo) |
| POST | `/api/ferias/{id}/cancelar/` | cancelar (sem corpo) |
| GET | `/api/colaboradores/{id}/saldo-ferias/?ano=2027` | saldo do ano |
| POST | `/api/auth/login/` | obter token |
| POST | `/api/auth/logout/` | invalidar token (204) |
| GET | `/api/auth/me/` | usuário autenticado |

### Códigos de status

| Código | Quando |
|---|---|
| 200 / 201 / 204 | sucesso |
| 400 | dados inválidos ou regra de negócio violada (e login errado) |
| 401 | sem token ou token inválido |
| 404 | registro inexistente |
| 409 | operação incompatível com o estado atual (excluir registro em uso, aprovar duas vezes) |

### Corpos de requisição

No `PUT`, envie todos os campos.

```jsonc
// departamento
{"nome": "Jurídico", "sigla": "JUR", "descricao": "", "limite_ferias_simultaneas": 1}

// cargo
{"nome": "Advogado", "nivel": "PLENO", "salario_minimo": "5000.00", "salario_maximo": "9000.00"}

// colaborador (departamento e cargo são IDs)
{"nome": "Marina Teste", "email": "marina@empresa.exemplo", "departamento": 3, "cargo": 5,
 "salario": "5000.00", "carga_horaria_semanal": 40, "data_admissao": "2022-01-10", "ativo": true}

// férias (o status começa PENDENTE e não é aceito no corpo)
{"colaborador": 6, "data_inicio": "2027-09-06", "data_fim": "2027-09-15", "observacao": ""}
```

Datas usam o formato `AAAA-MM-DD`.

### Exemplos de resposta

`POST /api/ferias/` → `201`

```json
{"id": 5, "colaborador": 6, "colaborador_nome": "Fabio Nunes", "departamento_sigla": "FIN",
 "data_inicio": "2027-09-06", "data_fim": "2027-09-15", "dias": 10, "status": "PENDENTE",
 "observacao": "", "criado_em": "2026-11-30T21:08:26-03:00",
 "avaliado_por": null, "avaliado_em": null}
```

`GET /api/colaboradores/1/` → `200`

```json
{"id": 1, "nome": "Ana Souza", "email": "ana@empresa.exemplo",
 "departamento": 1, "departamento_nome": "Tecnologia da Informação",
 "cargo": 3, "cargo_nome": "Desenvolvedor Sênior", "salario": "11000.00",
 "carga_horaria_semanal": 40, "data_admissao": "2020-03-02", "ativo": true}
```

Erros:

```json
{"data_fim": ["Saldo insuficiente em 2027: disponível 10 dia(s), solicitado 15."]}
```

```json
{"detail": "Somente solicitações pendentes podem ser aprovadas."}
```

---

## 5. Filtro, busca, ordenação e paginação

| Recurso | Filtros | Busca (`search`) | `ordering` |
|---|---|---|---|
| departamentos | `sigla` | nome, sigla, descrição | `id`, `nome`, `sigla`, `limite_ferias_simultaneas` |
| cargos | `nivel`, `salario_a_partir_de` (piso ≥), `salario_ate` (teto ≤) | nome | `id`, `nome`, `nivel`, `salario_minimo`, `salario_maximo` |
| colaboradores | `departamento`, `cargo`, `ativo`, `salario_minimo`, `salario_maximo`, `admitido_de`, `admitido_ate`, `carga_horaria_semanal` | nome, e-mail, cargo, departamento | `id`, `nome`, `salario`, `data_admissao` |
| ferias | `colaborador`, `status`, `departamento`, `inicio_de`, `inicio_ate`, `fim_ate` | nome e e-mail do colaborador, observação | `id`, `data_inicio`, `data_fim`, `criado_em`, `status` |

- `ordering=-salario` ordena de forma decrescente. Campo fora da lista é ignorado.
- A busca é parcial e não diferencia maiúsculas. No SQLite, isso não vale para letras
  acentuadas (`é` e `É` são diferentes).
- Paginação: `page` (padrão 1) e `page_size` (padrão 10, máximo 100). Acima de 100
  retorna `400`; página além da última retorna `200` com `results: []`.

```text
GET /api/colaboradores/?ativo=true&search=desenvolvedor&ordering=-salario&page=1&page_size=2
GET /api/ferias/?status=PENDENTE&departamento=1&ordering=data_inicio
GET /api/cargos/?nivel=PLENO&ordering=-salario_maximo
```

Formato da resposta (o mesmo das aulas):

```json
{"page": 1, "page_size": 2, "total_pages": 2, "results": ["..."]}
```

---

## 6. Testando as regras

Com o banco recém-populado em 2026 (as férias de demonstração são do ano seguinte):

| Requisição | Resultado esperado |
|---|---|
| `POST /api/ferias/2/aprovar/` (Bruno, mesmo período da Ana na TI) | 400, conflito no departamento |
| Férias para o colaborador 12 (Lucas) | 400, inativo |
| Férias para o colaborador 11 (Karina, admitida no dia do `seed`) | 400, período aquisitivo |
| Diego (4) de `2027-09-06` a `2027-09-15`, aprovar, depois pedir de `2027-11-01` a `2027-11-15` | 201, 200 e 400 por saldo |
| Colaborador 1 com salário `99999` | 400, fora da faixa do cargo |
| `DELETE /api/departamentos/1/` | 409, há colaboradores |

### Coleção ThunderClient

A pasta `http/` contém 22 requisições com verificações do status esperado. No ThunderClient, ou Bruno,
abra a pasta, escolha o ambiente **local** e execute em ordem (a primeira faz o login).
Rode a coleção inteira sobre um **banco recém-populado**, pois ela altera os dados.

---

## 7. Estrutura

```text
rh-pessoas/
├── config/                 # settings.py e urls.py (rotas)
├── rh/
│   ├── models.py           # as 4 entidades
│   ├── serializers.py      # JSON e validações
│   ├── regras.py           # regras de férias
│   ├── views.py            # ViewSets e ações
│   ├── filters.py          # filtros
│   ├── pagination.py       # formato da paginação
│   ├── admin.py
│   ├── tests.py
│   ├── migrations/
│   ├── management/commands/seed.py
│   └── static/rh/          # frontend: index.html, app.js, style.css
├── http/                   # coleção ThunderClient
├── manage.py
├── pyproject.toml
└── uv.lock
```

## 8. Limitações conhecidas

- Sem perfis de acesso: todo usuário autenticado pode aprovar, inclusive o próprio pedido.
- O Django Admin não aplica as regras escritas nos serializers (por isso férias são
  somente leitura nele).
- Mudar o departamento de alguém não revalida férias já aprovadas.
- Não há tratamento de aprovações simultâneas (dois usuários no mesmo instante).
- Os campos de seleção do frontend carregam até 100 opções.
- O usuário de demonstração (`rh_admin`) tem senha pública e o `seed` roda a cada build
  na Vercel. Para uso além de demonstração, troque a senha ou remova o `seed` do build.

---

## 9. Publicação (Vercel + Neon)

A aplicação está publicada em https://gestao-pessoas-api-two.vercel.app/ . O Django
serve a API e o frontend juntos, então não há um back-end separado para hospedar. O que
precisa ser externo é o **banco**: o disco da Vercel é somente leitura e não guarda o
`db.sqlite3`.

### Variáveis de ambiente

| Nome | Para quê |
|---|---|
| `DATABASE_URL` | String de conexão do PostgreSQL (Neon). Sem ela, usa SQLite local. |
| `DJANGO_SECRET_KEY` | Chave secreta do Django (gere uma aleatória). |
| `DJANGO_DEBUG` | `0` em produção. O padrão é `1`. |
| `DJANGO_ALLOWED_HOSTS` | Opcional. Na Vercel, `*.vercel.app` já é aceito automaticamente. |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Opcional. Para um domínio próprio, em HTTPS, separado por vírgulas. |

Para gerar a chave:

```bash
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

### Passo a passo

1. **Banco no Neon.** Crie um projeto em [neon.tech](https://neon.tech) (plano gratuito),
   clique em **Connect** e copie a string de conexão
   (`postgresql://USUARIO:SENHA@...neon.tech/neondb?sslmode=require`). Ela contém a
   senha do banco: não a coloque no repositório.
2. **Importe o repositório** em [vercel.com/new](https://vercel.com/new). O projeto é
   reconhecido como Django.
3. **Variáveis.** Antes de clicar em *Deploy*, cadastre `DATABASE_URL`,
   `DJANGO_SECRET_KEY` e `DJANGO_DEBUG=0`, marcadas para **Production**. Variável criada
   depois do primeiro deploy só vale após um **Redeploy**.
4. **Deploy.** O comando de build (`vercel.json`) executa `collectstatic`, `migrate`
   (cria as tabelas no Neon) e `seed` (dados de demonstração):

   ```json
   {
     "buildCommand": "python manage.py collectstatic --noinput && python manage.py migrate --noinput && python manage.py seed"
   }
   ```
5. **Conferir.** `/` abre o frontend, `/api/docs/` abre o Swagger, e
   `GET /api/colaboradores/` sem token retorna `401`.

### Problemas comuns

| Sintoma | Causa |
|---|---|
| `400 Bad Request` / `DisallowedHost` em todas as rotas | O domínio não está em `ALLOWED_HOSTS` |
| Página de erro amarela com `DEBUG = True` | Falta a variável `DJANGO_DEBUG=0` |
| `404` em todas as rotas, mas `/static/` funciona | Um `rewrites` no `vercel.json` altera o caminho visto pelo Django; não use |
| Erro de banco ou tabelas inexistentes | Falta `DATABASE_URL` ou o `migrate` não rodou no build |
| Build falha ao instalar dependências | `requirements.txt` salvo em UTF-16 (PowerShell); regenere com `uv export --no-hashes --no-dev --no-emit-project -o requirements.txt` |

> Depois de testar, gere uma nova senha do banco no Neon e uma nova `DJANGO_SECRET_KEY`
> se as credenciais tiverem sido compartilhadas.
