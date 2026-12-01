# Resumo para a apresentação

## 1. Domínio
Sistema de Gestão de Pessoas: departamentos, cargos, colaboradores e pedidos de férias.
O problema central é aprovar férias sem estourar saldo nem esvaziar um setor.

## 2. Entidades (4 tabelas)
- **Departamento**: define quantas pessoas podem estar de férias ao mesmo tempo.
- **Cargo**: define a faixa salarial.
- **Colaborador**: pertence a um departamento e a um cargo.
- **SolicitacaoFerias**: pertence a um colaborador e tem um status.

## 3. Fluxo de uma requisição
```text
URL (DefaultRouter) → ViewSet → autenticação/permissão → Serializer (validação e regras)
→ Model (ORM) → SQLite → resposta JSON
```
CRUD vem da `ModelViewSet`. Aprovar, rejeitar e cancelar são ações próprias (`@action`),
porque o cliente não pode simplesmente enviar `status: "APROVADA"`.

## 4. Persistência
SQLite com o ORM do Django. Os models viram tabelas por **migrations**
(`makemigrations` gera, `migrate` aplica). `PROTECT` impede apagar registros em uso.

## 5. Validações
- Do próprio campo: tipo, obrigatório, e-mail único, tamanho.
- Em `validate_<campo>`: tamanho do nome, carga horária, admissão não futura.
- Em `validate`: comparam campos (salário × faixa do cargo).
- Entrada inválida → `400` com a mensagem por campo.

## 6. Regra de negócio principal
**Conflito de férias no departamento** (`rh/regras.py`, `validar_limite_departamento`):
busca as férias aprovadas que cruzam o período e confere **dia a dia** quantos colegas
estão ausentes. Também há: inativo, período aquisitivo, antecedência, duração,
sobreposição e saldo anual.

Por que validar de novo na aprovação? Dois pedidos pendentes podem coexistir; depois que
o primeiro é aprovado, o segundo deixa de ser possível.

## 7. Consultas
- **Filtro**: valores exatos ou intervalos (`django-filter`).
- **Busca**: texto parcial em vários campos (`SearchFilter`).
- **Ordenação**: `OrderingFilter`; `-` inverte.
- **Paginação**: `RHPagination`, mesmo formato da Aula 25.

## 8. Extras
- **Frontend Vue 3**: usa `fetch` na própria API, mostra os erros do backend.
- **4 entidades** relacionadas.
- **Autenticação por token**: login devolve o token, enviado em `Authorization: Token ...`;
  o usuário identificado fica registrado em `avaliado_por`.
- **Publicação**: não realizada.

## Roteiro de demonstração (uns 8 minutos)
Antes: apague `db.sqlite3`, rode `migrate`, `seed` e `runserver`.

1. Sem login, mostrar departamentos (público) e que férias pede login.
2. Entrar com `rh_admin` / `rh-demo-2026`.
3. Férias → **Aprovar** o pedido do Bruno → erro de conflito com a Ana.
4. **Aprovar** o do Diego → mostra "avaliado por rh_admin".
5. Colaboradores → buscar, filtrar, ordenar por salário, 5 por página.
6. Editar a Ana com salário 99999 → erro; corrigir para 11500 → salva (PUT).
7. Departamentos → criar e excluir um (POST e DELETE); tentar excluir a TI (409).
8. Swagger → `GET` de um colaborador, um `404` (id 9999) e um `401` sem token.
9. Reiniciar o servidor e mostrar que os dados continuam.

## Perguntas prováveis
- **PUT × PATCH?** PUT substitui o recurso inteiro (todos os campos); PATCH altera parte.
- **400 × 409?** 400: o que foi enviado viola validação ou regra. 409: o estado do
  registro não permite a operação.
- **401 × 404?** 401: não autenticado. 404: o registro não existe.
- **Por que `regras.py` separado?** A mesma regra é usada ao criar e ao aprovar.
- **Por que o saldo não é uma coluna?** É calculado a partir das solicitações, então não
  fica desatualizado.
- **O que é `select_related`?** Traz o departamento e o cargo na mesma consulta SQL.
- **O que melhoraria?** Perfis (gestor × colaborador), fracionamento conforme a CLT e
  publicação.

> Antes de apresentar, leia `models.py`, `serializers.py`, `regras.py` e `views.py` e
> tente alterar uma regra (ex.: antecedência para 45 dias). O professor avalia se você
> sabe explicar o código.
