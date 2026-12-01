// Cada recurso é descrito aqui; a tela (index.html) é a mesma para todos.
const NIVEIS = [["JUNIOR", "Júnior"], ["PLENO", "Pleno"], ["SENIOR", "Sênior"], ["GESTAO", "Gestão"]];
const STATUS = [["PENDENTE", "Pendente"], ["APROVADA", "Aprovada"], ["REJEITADA", "Rejeitada"], ["CANCELADA", "Cancelada"]];
const SIM_NAO = [["true", "Ativos"], ["false", "Inativos"]];

const RECURSOS = {
  ferias: {
    titulo: "Férias",
    protegido: true,
    colunas: [["colaborador_nome", "Colaborador"], ["departamento_sigla", "Depto."], ["data_inicio", "Início"],
      ["data_fim", "Fim"], ["dias", "Dias"], ["status", "Status"], ["avaliado_por", "Avaliado por"]],
    campos: [
      { nome: "colaborador", rotulo: "Colaborador", opcoes: "colaboradores" },
      { nome: "data_inicio", rotulo: "Início", tipo: "date" },
      { nome: "data_fim", rotulo: "Fim", tipo: "date" },
      { nome: "observacao", rotulo: "Observação" },
    ],
    filtros: [
      { nome: "status", rotulo: "Status", opcoes: STATUS },
      { nome: "departamento", rotulo: "Departamento", opcoes: "departamentos" },
      { nome: "inicio_de", rotulo: "Início a partir de", tipo: "date" },
    ],
    ordens: [["data_inicio", "Início (mais cedo)"], ["-data_inicio", "Início (mais tarde)"], ["-criado_em", "Pedido mais recente"]],
  },
  colaboradores: {
    titulo: "Colaboradores",
    protegido: true,
    colunas: [["nome", "Nome"], ["email", "E-mail"], ["departamento_nome", "Departamento"], ["cargo_nome", "Cargo"],
      ["salario", "Salário (R$)"], ["data_admissao", "Admissão"], ["ativo", "Ativo"]],
    campos: [
      { nome: "nome", rotulo: "Nome" },
      { nome: "email", rotulo: "E-mail", tipo: "email" },
      { nome: "departamento", rotulo: "Departamento", opcoes: "departamentos" },
      { nome: "cargo", rotulo: "Cargo", opcoes: "cargos" },
      { nome: "salario", rotulo: "Salário (R$)", tipo: "number", passo: "0.01" },
      { nome: "carga_horaria_semanal", rotulo: "Horas semanais", tipo: "number", padrao: 44 },
      { nome: "data_admissao", rotulo: "Data de admissão", tipo: "date" },
      { nome: "ativo", rotulo: "Ativo", tipo: "checkbox", padrao: true },
    ],
    filtros: [
      { nome: "departamento", rotulo: "Departamento", opcoes: "departamentos" },
      { nome: "cargo", rotulo: "Cargo", opcoes: "cargos" },
      { nome: "ativo", rotulo: "Situação", opcoes: SIM_NAO },
      { nome: "salario_minimo", rotulo: "Salário mínimo", tipo: "number" },
    ],
    ordens: [["nome", "Nome (A-Z)"], ["-nome", "Nome (Z-A)"], ["-salario", "Maior salário"], ["data_admissao", "Mais antigos"]],
  },
  departamentos: {
    titulo: "Departamentos",
    colunas: [["sigla", "Sigla"], ["nome", "Nome"], ["descricao", "Descrição"], ["limite_ferias_simultaneas", "Limite em férias"]],
    campos: [
      { nome: "nome", rotulo: "Nome" },
      { nome: "sigla", rotulo: "Sigla" },
      { nome: "descricao", rotulo: "Descrição" },
      { nome: "limite_ferias_simultaneas", rotulo: "Máx. pessoas em férias", tipo: "number", padrao: 1 },
    ],
    filtros: [{ nome: "sigla", rotulo: "Sigla", tipo: "text" }],
    ordens: [["nome", "Nome"], ["sigla", "Sigla"]],
  },
  cargos: {
    titulo: "Cargos",
    colunas: [["nome", "Nome"], ["nivel", "Nível"], ["salario_minimo", "Salário mínimo"], ["salario_maximo", "Salário máximo"]],
    campos: [
      { nome: "nome", rotulo: "Nome" },
      { nome: "nivel", rotulo: "Nível", opcoes: NIVEIS },
      { nome: "salario_minimo", rotulo: "Salário mínimo", tipo: "number", passo: "0.01" },
      { nome: "salario_maximo", rotulo: "Salário máximo", tipo: "number", passo: "0.01" },
    ],
    filtros: [{ nome: "nivel", rotulo: "Nível", opcoes: NIVEIS }],
    ordens: [["nome", "Nome"], ["salario_minimo", "Menor piso"], ["-salario_maximo", "Maior teto"]],
  },
};

Vue.createApp({
  data() {
    return {
      recursos: RECURSOS,
      aba: "departamentos",
      token: sessionStorage.getItem("token"),
      usuario: "",
      login: { username: "", password: "" },
      itens: [],
      listas: { colaboradores: [], departamentos: [], cargos: [] },
      consulta: {},
      pagina: 1,
      totalPaginas: 0,
      form: null,
      editando: null,
      erros: [],
      sucesso: "",
    };
  },
  computed: {
    recurso() { return this.recursos[this.aba]; },
  },
  async mounted() {
    if (this.token) {
      try {
        this.usuario = (await this.api("auth/me/")).username;
        return this.abrir("ferias");
      } catch (e) {
        this.limparSessao();
      }
    }
    this.abrir("departamentos");
  },
  methods: {
    // Único ponto que conversa com a API.
    async api(caminho, metodo = "GET", corpo) {
      const headers = { "Content-Type": "application/json" };
      if (this.token) headers.Authorization = `Token ${this.token}`;
      const resposta = await fetch(`/api/${caminho}`, {
        method: metodo,
        headers,
        credentials: "omit", // usa só o token, ignora a sessão do Admin
        body: corpo ? JSON.stringify(corpo) : undefined,
      });
      const dados = resposta.status === 204 ? null : await resposta.json().catch(() => null);
      if (!resposta.ok) throw { status: resposta.status, dados };
      return dados;
    },
    mostrarErro(e) {
      this.sucesso = "";
      if (!e.dados) {
        this.erros = [`Falha na comunicação com a API (${e.status || e.message}).`];
        return;
      }
      this.erros = Object.entries(e.dados).map(([campo, msg]) => {
        const texto = [].concat(msg).join(" ");
        return ["detail", "non_field_errors"].includes(campo) ? texto : `${campo}: ${texto}`;
      });
      window.scrollTo(0, 0);
    },
    avisar(texto) {
      this.erros = [];
      this.sucesso = texto;
    },
    // Executa uma operação e mostra o erro da API se algo falhar.
    async tentar(operacao) {
      this.erros = [];
      this.sucesso = "";
      try {
        await operacao();
      } catch (e) {
        if (e.status === 401) this.limparSessao();
        this.mostrarErro(e);
      }
    },
    entrar() {
      return this.tentar(async () => {
        this.token = (await this.api("auth/login/", "POST", this.login)).token;
        sessionStorage.setItem("token", this.token);
        this.usuario = (await this.api("auth/me/")).username;
        this.login = { username: "", password: "" };
        await this.abrir("ferias");
      });
    },
    sair() {
      return this.tentar(async () => {
        await this.api("auth/logout/", "POST");
        this.limparSessao();
        await this.abrir("departamentos");
      });
    },
    limparSessao() {
      this.token = null;
      this.usuario = "";
      this.form = null;
      sessionStorage.removeItem("token");
    },
    async abrir(chave) {
      this.aba = chave;
      this.form = null;
      this.itens = [];
      this.pagina = 1;
      this.totalPaginas = 0;
      this.consulta = { search: "", ordering: this.recurso.ordens[0][0], page_size: "10" };
      this.recurso.filtros.forEach((f) => (this.consulta[f.nome] = ""));
      await this.tentar(async () => {
        if (this.recurso.protegido && !this.token) return;
        await this.carregarListas();
        await this.carregar();
      });
    },
    async carregarListas() {
      // Opções dos campos de seleção (até 100 itens, o limite da API).
      const nomes = ["departamentos", "cargos", ...(this.token ? ["colaboradores"] : [])];
      for (const nome of nomes) {
        this.listas[nome] = (await this.api(`${nome}/?page_size=100&ordering=nome`)).results;
      }
    },
    async carregar() {
      const parametros = new URLSearchParams({ page: this.pagina });
      for (const [chave, valor] of Object.entries(this.consulta)) {
        if (valor !== "") parametros.set(chave, valor);
      }
      const aba = this.aba;
      const dados = await this.api(`${aba}/?${parametros}`);
      if (aba !== this.aba) return; // o usuário já trocou de aba
      this.itens = dados.results;
      this.totalPaginas = dados.total_pages;
      // Se a última linha de uma página foi excluída, volta uma página.
      if (!this.itens.length && this.pagina > 1) {
        this.pagina -= 1;
        await this.carregar();
      }
    },
    buscar() {
      this.pagina = 1;
      return this.tentar(() => this.carregar());
    },
    irPara(pagina) {
      this.pagina = pagina;
      return this.tentar(() => this.carregar());
    },
    opcoesDe(campo) {
      if (Array.isArray(campo.opcoes)) {
        return campo.opcoes.map(([valor, texto]) => ({ valor, texto }));
      }
      return this.listas[campo.opcoes].map((i) => ({ valor: i.id, texto: i.nome }));
    },
    formatar(valor, coluna = "") {
      // Colunas de salário no formato brasileiro (ex.: 11.000,00).
      if (coluna.startsWith("salario")) {
        return Number(valor).toLocaleString("pt-BR", { minimumFractionDigits: 2 });
      }
      if (valor === true) return "Sim";
      if (valor === false) return "Não";
      if (/^\d{4}-\d{2}-\d{2}$/.test(valor)) return valor.split("-").reverse().join("/");
      return valor === "" ? "—" : valor ?? "—";
    },
    novo() {
      this.editando = null;
      this.form = Object.fromEntries(this.recurso.campos.map((c) => [c.nome, c.padrao ?? ""]));
    },
    editar(item) {
      this.editando = item.id;
      this.form = Object.fromEntries(this.recurso.campos.map((c) => [c.nome, item[c.nome]]));
      window.scrollTo(0, 0);
    },
    salvar() {
      return this.tentar(async () => {
        // Novo registro: POST. Edição: PUT (atualização completa).
        const url = this.editando ? `${this.aba}/${this.editando}/` : `${this.aba}/`;
        await this.api(url, this.editando ? "PUT" : "POST", this.form);
        this.form = null;
        await this.carregarListas();
        await this.carregar();
        this.avisar("Registro salvo.");
      });
    },
    excluir(item) {
      const nome = item.nome || item.colaborador_nome;
      if (!confirm(`Excluir o registro de "${nome}"?`)) return;
      return this.tentar(async () => {
        await this.api(`${this.aba}/${item.id}/`, "DELETE");
        await this.carregarListas();
        await this.carregar();
        this.avisar("Registro excluído.");
      });
    },
    acao(item, nome) {
      return this.tentar(async () => {
        await this.api(`ferias/${item.id}/${nome}/`, "POST");
        await this.carregar();
        this.avisar(`Ação "${nome}" realizada.`);
      });
    },
    saldo(item) {
      const ano = prompt("Consultar saldo de férias de qual ano?", new Date().getFullYear() + 1);
      if (!ano) return;
      return this.tentar(async () => {
        const dados = await this.api(`colaboradores/${item.id}/saldo-ferias/?ano=${encodeURIComponent(ano)}`);
        this.avisar(`${item.nome}: ${dados.saldo_dias} dia(s) disponíveis em ${dados.ano}.`);
      });
    },
  },
}).mount("#app");
