import unicodedata
from datetime import date

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from rh.models import Cargo, Colaborador, Departamento, SolicitacaoFerias

USUARIO = "rh_admin"
SENHA = "rh-demo-2026"  


MAIS_DEPARTAMENTOS = [
    ("Marketing", "MKT", "Marca e comunicação", 1),
    ("Logística", "LOG", "Estoque e entregas", 2),
    ("Atendimento", "ATD", "Suporte aos clientes", 2),
    ("Operações", "OPS", "Processos internos", 2),
]

# (nome, nível, salário mínimo, salário máximo)
MAIS_CARGOS = [
    ("Designer", "PLENO", 4000, 8000),
    ("Analista de Marketing", "PLENO", 4000, 7500),
    ("Analista de Logística", "PLENO", 3800, 7000),
    ("Atendente", "JUNIOR", 2000, 3500),
    ("Assistente Administrativo", "JUNIOR", 2200, 4000),
    ("Supervisor de Operações", "SENIOR", 7000, 12000),
    ("Coordenador", "GESTAO", 8000, 14000),
]

# (nome, sigla do departamento, cargo, salário, horas semanais, admissão)
MAIS_COLABORADORES = [
    ("Marcos Vieira", "MKT", "Coordenador", 9500, 44, date(2019, 4, 1)),
    ("Natália Prado", "MKT", "Designer", 5600, 40, date(2022, 3, 14)),
    ("Otávio Reis", "MKT", "Analista de Marketing", 5200, 44, date(2023, 6, 5)),
    ("Patrícia Gomes", "LOG", "Coordenador", 9000, 44, date(2020, 1, 20)),
    ("Rafael Teixeira", "LOG", "Analista de Logística", 4600, 44, date(2021, 8, 2)),
    ("Sabrina Moraes", "LOG", "Analista de Logística", 4200, 44, date(2024, 2, 12)),
    ("Tadeu Barros", "LOG", "Assistente Administrativo", 2600, 44, date(2022, 10, 17)),
    ("Ursula Pinto", "ATD", "Atendente", 2400, 36, date(2023, 3, 6)),
    ("Vinícius Castro", "ATD", "Atendente", 2300, 36, date(2024, 5, 20)),
    ("Wesley Cardoso", "ATD", "Atendente", 2500, 36, date(2022, 9, 12)),
    ("Yasmin Freitas", "ATD", "Coordenador", 8500, 44, date(2021, 2, 8)),
    ("André Moreira", "OPS", "Supervisor de Operações", 8800, 44, date(2018, 11, 5)),
    ("Beatriz Campos", "OPS", "Assistente Administrativo", 3000, 44, date(2023, 11, 27)),
    ("Caio Duarte", "OPS", "Assistente Administrativo", 2800, 30, date(2024, 7, 1)),
    ("Daniela Farias", "FIN", "Assistente Administrativo", 3200, 44, date(2022, 4, 4)),
    ("Eduardo Melo", "COM", "Vendedor", 4100, 44, date(2020, 8, 10)),
    ("Fernanda Lopes", "COM", "Vendedor", 3600, 44, date(2023, 4, 24)),
    ("Gustavo Nogueira", "RH", "Assistente Administrativo", 2900, 44, date(2024, 1, 15)),
]

# (nome, mês, dia inicial, dia final, status, observação) no ano que vem
MAIS_FERIAS = [
    ("Natália Prado", 8, 2, 16, "APROVADA", "Intercâmbio"),
    ("Rafael Teixeira", 8, 9, 18, "APROVADA", "Mudança de casa"),
    ("Ursula Pinto", 9, 13, 22, "PENDENTE", "Descanso"),
    ("Wesley Cardoso", 9, 13, 22, "PENDENTE", "Viagem"),
    ("André Moreira", 10, 4, 23, "APROVADA", "Férias programadas"),
    ("Daniela Farias", 10, 18, 27, "REJEITADA", "Período de fechamento"),
    ("Eduardo Melo", 11, 8, 17, "PENDENTE", "Casamento"),
    ("Otávio Reis", 11, 8, 22, "CANCELADA", "Plano alterado"),
    ("Patrícia Gomes", 12, 6, 20, "APROVADA", "Fim de ano"),
    ("Gustavo Nogueira", 12, 13, 22, "PENDENTE", "Fim de ano"),
]


def email_de(nome):
    """Primeiro nome, sem acentos, no domínio fictício."""
    primeiro = unicodedata.normalize("NFKD", nome.split()[0])
    return primeiro.encode("ascii", "ignore").decode().lower() + "@empresa.exemplo"


class Command(BaseCommand):
    help = "Cria o usuário de teste e dados de demonstração."

    @transaction.atomic
    def handle(self, *args, **options):
        usuario, criado = User.objects.get_or_create(
            username=USUARIO, defaults={"is_staff": True, "is_superuser": True}
        )
        if criado:
            usuario.set_password(SENHA)
            usuario.save()

        if Departamento.objects.exists():
            self.stdout.write("Já há dados no banco; nada foi alterado.")
            return

        ti, rh, fin, com = [
            Departamento.objects.create(
                nome=nome, sigla=sigla, descricao=descricao,
                limite_ferias_simultaneas=limite,
            )
            for nome, sigla, descricao, limite in [
                ("Tecnologia da Informação", "TI", "Sistemas e infraestrutura", 1),
                ("Recursos Humanos", "RH", "Gestão de pessoas", 1),
                ("Financeiro", "FIN", "Contas e orçamento", 1),
                ("Comercial", "COM", "Vendas e relacionamento", 2),
            ]
        ]

        dev_jr, dev_pl, dev_sr, analista_rh, analista_fin, vendedor, gerente = [
            Cargo.objects.create(
                nome=nome, nivel=nivel, salario_minimo=minimo, salario_maximo=maximo
            )
            for nome, nivel, minimo, maximo in [
                ("Desenvolvedor Júnior", "JUNIOR", 3000, 5000),
                ("Desenvolvedor Pleno", "PLENO", 5000, 9000),
                ("Desenvolvedor Sênior", "SENIOR", 9000, 15000),
                ("Analista de RH", "PLENO", 3500, 7000),
                ("Analista Financeiro", "PLENO", 4000, 8000),
                ("Vendedor", "JUNIOR", 2500, 6000),
                ("Gerente", "GESTAO", 10000, 20000),
            ]
        ]

        hoje = timezone.localdate()
        pessoas = [
            ("Ana Souza", ti, dev_sr, 11000, 40, date(2020, 3, 2), True),
            ("Bruno Lima", ti, dev_pl, 6500, 40, date(2022, 7, 11), True),
            ("Carla Mendes", ti, dev_jr, 3800, 40, date(2023, 1, 9), True),
            ("Diego Rocha", rh, analista_rh, 4500, 44, date(2021, 5, 3), True),
            ("Elisa Martins", rh, gerente, 12500, 44, date(2018, 9, 17), True),
            ("Fabio Nunes", fin, analista_fin, 5200, 44, date(2022, 2, 1), True),
            ("Gabriela Alves", fin, analista_fin, 4800, 30, date(2023, 8, 21), True),
            ("Henrique Costa", com, vendedor, 3100, 44, date(2021, 11, 8), True),
            ("Isabela Ramos", com, vendedor, 3400, 44, date(2024, 4, 15), True),
            ("João Pereira", com, gerente, 11000, 44, date(2019, 6, 24), True),
            # Casos para demonstrar as regras:
            ("Karina Duarte", ti, dev_jr, 3200, 40, hoje, True),  # recém-admitida
            ("Lucas Farias", com, vendedor, 2900, 44, date(2022, 10, 3), False),  # inativo
        ]
        colaboradores = {}
        for nome, depto, cargo, salario, carga, admissao, ativo in pessoas:
            colaboradores[nome.split()[0]] = Colaborador.objects.create(
                nome=nome, email=email_de(nome), departamento=depto, cargo=cargo,
                salario=salario, carga_horaria_semanal=carga,
                data_admissao=admissao, ativo=ativo,
            )

        # Férias no ano que vem, para as datas continuarem futuras.
        ano = hoje.year + 1
        for nome, inicio, fim, status, observacao in [
            ("Ana", date(ano, 3, 1), date(ano, 3, 15), "APROVADA", "Viagem em família"),
            ("Bruno", date(ano, 3, 10), date(ano, 3, 19), "PENDENTE", "Conflita com a Ana"),
            ("Diego", date(ano, 5, 3), date(ano, 5, 22), "PENDENTE", "Descanso"),
            ("Henrique", date(ano, 7, 5), date(ano, 7, 14), "APROVADA", "Férias de julho"),
        ]:
            SolicitacaoFerias.objects.create(
                colaborador=colaboradores[nome], data_inicio=inicio, data_fim=fim,
                status=status, observacao=observacao,
                avaliado_por=usuario if status == "APROVADA" else None,
                avaliado_em=timezone.now() if status == "APROVADA" else None,
            )

        self.criar_dados_adicionais(usuario, ano)

        self.stdout.write(self.style.SUCCESS(
            f"Dados criados. Login de teste: {USUARIO} / {SENHA}"
        ))

    def criar_dados_adicionais(self, usuario, ano):
        for nome, sigla, descricao, limite in MAIS_DEPARTAMENTOS:
            Departamento.objects.create(
                nome=nome, sigla=sigla, descricao=descricao,
                limite_ferias_simultaneas=limite,
            )

        for nome, nivel, minimo, maximo in MAIS_CARGOS:
            Cargo.objects.create(
                nome=nome, nivel=nivel, salario_minimo=minimo, salario_maximo=maximo
            )

        for nome, sigla, cargo, salario, carga, admissao in MAIS_COLABORADORES:
            Colaborador.objects.create(
                nome=nome, email=email_de(nome),
                departamento=Departamento.objects.get(sigla=sigla),
                cargo=Cargo.objects.get(nome=cargo),
                salario=salario, carga_horaria_semanal=carga, data_admissao=admissao,
            )

        for nome, mes, inicio, fim, status, observacao in MAIS_FERIAS:
            avaliada = status != "PENDENTE"
            SolicitacaoFerias.objects.create(
                colaborador=Colaborador.objects.get(nome=nome),
                data_inicio=date(ano, mes, inicio), data_fim=date(ano, mes, fim),
                status=status, observacao=observacao,
                avaliado_por=usuario if avaliada else None,
                avaliado_em=timezone.now() if avaliada else None,
            )