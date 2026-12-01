from datetime import timedelta

from django.contrib.auth.models import User
from django.utils import timezone
from rest_framework.test import APITestCase

from .models import Cargo, Colaborador, Departamento, SolicitacaoFerias


class RHTests(APITestCase):
    def setUp(self):
        self.usuario = User.objects.create_user("teste", password="senha-de-teste")
        self.depto = Departamento.objects.create(nome="Tecnologia", sigla="TI")
        self.cargo = Cargo.objects.create(
            nome="Dev", nivel="PLENO", salario_minimo=5000, salario_maximo=9000
        )
        self.ana = self.criar_colaborador("Ana", "ana@teste.exemplo")
        self.bia = self.criar_colaborador("Bia", "bia@teste.exemplo")
        self.inicio = timezone.localdate() + timedelta(days=60)
        self.client.force_authenticate(self.usuario)

    def criar_colaborador(self, nome, email, dias_de_casa=800):
        return Colaborador.objects.create(
            nome=f"{nome} Teste", email=email, departamento=self.depto,
            cargo=self.cargo, salario=6000,
            data_admissao=timezone.localdate() - timedelta(days=dias_de_casa),
        )

    def pedir(self, colaborador, inicio=None, dias=10):
        inicio = inicio or self.inicio
        return self.client.post("/api/ferias/", {
            "colaborador": colaborador.pk,
            "data_inicio": inicio,
            "data_fim": inicio + timedelta(days=dias - 1),
            "observacao": "",
        }, format="json")

    def dados_colaborador(self, **mudancas):
        return {
            "nome": "Caio Teste", "email": "caio@teste.exemplo",
            "departamento": self.depto.pk, "cargo": self.cargo.pk,
            "salario": "6000.00", "carga_horaria_semanal": 40,
            "data_admissao": "2022-01-10", "ativo": True, **mudancas,
        }

    def test_crud_colaborador(self):
        r = self.client.post("/api/colaboradores/", self.dados_colaborador(), format="json")
        self.assertEqual(r.status_code, 201)
        url = f"/api/colaboradores/{r.data['id']}/"
        self.assertEqual(self.client.get(url).status_code, 200)
        r = self.client.put(url, self.dados_colaborador(salario="7000.00"), format="json")
        self.assertEqual(r.data["salario"], "7000.00")
        self.assertEqual(self.client.delete(url).status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_put_incompleto_retorna_400(self):
        dados = self.dados_colaborador(email="ana@teste.exemplo")
        del dados["ativo"]
        r = self.client.put(f"/api/colaboradores/{self.ana.pk}/", dados, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("ativo", r.data)

    def test_salario_fora_da_faixa(self):
        r = self.client.post(
            "/api/colaboradores/", self.dados_colaborador(salario="20000.00"), format="json"
        )
        self.assertEqual(r.status_code, 400)
        self.assertIn("salario", r.data)

    def test_ferias_validas(self):
        r = self.pedir(self.ana)
        self.assertEqual(r.status_code, 201)
        self.assertEqual((r.data["status"], r.data["dias"]), ("PENDENTE", 10))

    def test_colaborador_inativo(self):
        self.ana.ativo = False
        self.ana.save()
        self.assertEqual(self.pedir(self.ana).status_code, 400)

    def test_periodo_aquisitivo(self):
        novo = self.criar_colaborador("Novo", "novo@teste.exemplo", dias_de_casa=30)
        self.assertEqual(self.pedir(novo).status_code, 400)

    def test_antecedencia_e_duracao(self):
        cedo = timezone.localdate() + timedelta(days=10)
        self.assertEqual(self.pedir(self.ana, inicio=cedo).status_code, 400)
        self.assertEqual(self.pedir(self.ana, dias=3).status_code, 400)
        self.assertEqual(self.pedir(self.ana, dias=31).status_code, 400)

    def test_saldo_insuficiente(self):
        # Começa em 1º de fevereiro para os dois pedidos caírem no mesmo ano.
        base = self.inicio.replace(year=self.inicio.year + 1, month=2, day=1)
        self.assertEqual(self.pedir(self.ana, inicio=base, dias=20).status_code, 201)
        r = self.pedir(self.ana, inicio=base + timedelta(days=90), dias=15)
        self.assertEqual(r.status_code, 400)
        self.assertIn("Saldo insuficiente", str(r.data))

    def test_sobreposicao_do_mesmo_colaborador(self):
        self.pedir(self.ana)
        self.assertEqual(self.pedir(self.ana).status_code, 400)

    def test_conflito_no_departamento_ao_aprovar(self):
        # Dois pedidos pendentes podem coexistir; só um é aprovado.
        a = self.pedir(self.ana).data["id"]
        b = self.pedir(self.bia).data["id"]
        r = self.client.post(f"/api/ferias/{a}/aprovar/")
        self.assertEqual((r.status_code, r.data["avaliado_por"]), (200, "teste"))
        r = self.client.post(f"/api/ferias/{b}/aprovar/")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(SolicitacaoFerias.objects.get(pk=b).status, "PENDENTE")

    def test_transicoes_invalidas_retornam_409(self):
        pk = self.pedir(self.ana).data["id"]
        self.client.post(f"/api/ferias/{pk}/aprovar/")
        self.assertEqual(self.client.post(f"/api/ferias/{pk}/aprovar/").status_code, 409)
        self.assertEqual(self.client.delete(f"/api/ferias/{pk}/").status_code, 409)
        self.assertEqual(self.client.post(f"/api/ferias/{pk}/cancelar/").status_code, 200)
        self.assertEqual(self.client.delete(f"/api/ferias/{pk}/").status_code, 204)

    def test_excluir_departamento_em_uso(self):
        r = self.client.delete(f"/api/departamentos/{self.depto.pk}/")
        self.assertEqual(r.status_code, 409)

    def test_consultas_e_paginacao(self):
        r = self.client.get(
            "/api/colaboradores/?search=teste&ativo=true&ordering=-nome&page_size=1"
        )
        self.assertEqual(r.data["total_pages"], 2)
        self.assertEqual(r.data["results"][0]["nome"], "Bia Teste")
        self.assertEqual(self.client.get("/api/colaboradores/?page=99").data["results"], [])
        self.assertEqual(self.client.get("/api/colaboradores/?page_size=101").status_code, 400)

    def test_autenticacao(self):
        self.client.force_authenticate(None)
        self.assertEqual(self.client.get("/api/departamentos/").status_code, 200)
        self.assertEqual(self.client.get("/api/colaboradores/").status_code, 401)
        r = self.client.post(
            "/api/auth/login/", {"username": "teste", "password": "senha-de-teste"}
        )
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {r.data['token']}")
        self.assertEqual(self.client.get("/api/auth/me/").data["username"], "teste")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_nome_de_cargo_curto(self):
        r = self.client.post("/api/cargos/", {
            "nome": "AB", "nivel": "PLENO",
            "salario_minimo": "1000.00", "salario_maximo": "2000.00",
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("nome", r.data)

    def test_sigla_com_simbolo(self):
        r = self.client.post("/api/departamentos/", {
            "nome": "Jurídico", "sigla": "J-R", "descricao": "",
            "limite_ferias_simultaneas": 1,
        }, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("sigla", r.data)

    def test_saldo_de_ferias(self):
        self.pedir(self.ana, dias=10)
        r = self.client.get(
            f"/api/colaboradores/{self.ana.pk}/saldo-ferias/?ano={self.inicio.year}"
        )
        self.assertEqual(r.data["saldo_dias"], 20)
