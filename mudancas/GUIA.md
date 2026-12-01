# Guia dos commits

Aplique na ordem, um por vez. Os comandos são executados dentro de `rh-pessoas`; a pasta `mudancas` fica **ao lado** dela, não dentro.

## Antes de começar

1. Extraia o `mudancas.zip` de modo que a pasta `mudancas` fique ao lado de `rh-pessoas`.
2. Se o projeto ainda não tem nenhum commit, crie o primeiro:

```bash
git init
git add .
git commit -m "feat: versão inicial do projeto de gestão de pessoas"
```

3. Se aparecer erro no `git apply`, nada é alterado. Pare e confira se o número anterior foi aplicado.

Ao final: `uv run python manage.py test rh` (17 testes) e `git push`.

## 1. Títulos do Admin em português

Conferir: Abrir /admin/

```bash
git apply --ignore-whitespace ../mudancas/01.patch
git add -A
git commit -m "feat(admin): personaliza os títulos do painel"
```

## 2. Filtro por nível; busca e navegação por data nas férias

Conferir: Admin > Cargos e Solicitações de férias

```bash
git apply --ignore-whitespace ../mudancas/02.patch
git add -A
git commit -m "feat(admin): adiciona filtros e busca em cargos e férias"
```

## 3. Nova opção de ordenação

Conferir: /api/departamentos/?ordering=-limite_ferias_simultaneas

```bash
git apply --ignore-whitespace ../mudancas/03.patch
git add -A
git commit -m "feat(api): permite ordenar departamentos pelo limite de férias"
```

## 4. Filtro exato por horas semanais

Conferir: Swagger: colaboradores com carga_horaria_semanal=40

```bash
git apply --ignore-whitespace ../mudancas/04.patch
git add -A
git commit -m "feat(api): adiciona filtro por carga horária"
```

## 5. Parâmetro fim_ate

Conferir: Swagger: férias com fim_ate=2027-03-31

```bash
git apply --ignore-whitespace ../mudancas/05.patch
git add -A
git commit -m "feat(api): adiciona filtro de férias pela data final"
```

## 6. Busca de férias também pelo e-mail

Conferir: Tela Férias: buscar diego@

```bash
git apply --ignore-whitespace ../mudancas/06.patch
git add -A
git commit -m "feat(api): inclui o e-mail na busca de férias"
```

## 7. Nova validação em CargoSerializer

Conferir: Criar cargo chamado AB: erro 400

```bash
git apply --ignore-whitespace ../mudancas/07.patch
git add -A
git commit -m "feat(validacao): exige 3 caracteres no nome do cargo"
```

## 8. Recusa símbolos e espaços na sigla

Conferir: Criar departamento com sigla T-I: erro 400

```bash
git apply --ignore-whitespace ../mudancas/08.patch
git add -A
git commit -m "feat(validacao): restringe a sigla a letras e números"
```

## 9. Dois testes novos

Conferir: uv run python manage.py test rh

```bash
git apply --ignore-whitespace ../mudancas/09.patch
git add -A
git commit -m "test: cobre as validações de cargo e sigla"
```

## 10. Um teste novo

Conferir: uv run python manage.py test rh

```bash
git apply --ignore-whitespace ../mudancas/10.patch
git add -A
git commit -m "test: cobre a consulta de saldo de férias"
```

## 11. Favicon

Conferir: Ver a aba do navegador (Ctrl+F5)

```bash
git apply --ignore-whitespace ../mudancas/11.patch
git add -A
git commit -m "feat(front): adiciona ícone na aba do navegador"
```

## 12. Link ao lado do Swagger

Conferir: Menu da tela

```bash
git apply --ignore-whitespace ../mudancas/12.patch
git add -A
git commit -m "feat(front): adiciona link para o Redoc"
```

## 13. Efeito na tabela

Conferir: Passar o mouse na tabela

```bash
git apply --ignore-whitespace ../mudancas/13.patch
git add -A
git commit -m "style(front): destaca a linha sob o mouse"
```

## 14. Etiqueta colorida por status

Conferir: Tela Férias

```bash
git apply --ignore-whitespace ../mudancas/14.patch
git add -A
git commit -m "style(front): colore o status das férias"
```

## 15. Descrição vazia deixa de aparecer em branco

Conferir: Departamento sem descrição

```bash
git apply --ignore-whitespace ../mudancas/15.patch
git add -A
git commit -m "fix(front): mostra travessão em campos vazios"
```

## 16. 11000.00 passa a aparecer como 11.000,00

Conferir: Telas Colaboradores e Cargos

```bash
git apply --ignore-whitespace ../mudancas/16.patch
git add -A
git commit -m "feat(front): formata salários no padrão brasileiro"
```

## 17. Confirmação mais clara

Conferir: Clicar em Excluir

```bash
git apply --ignore-whitespace ../mudancas/17.patch
git add -A
git commit -m "feat(front): mostra o nome na confirmação de exclusão"
```
