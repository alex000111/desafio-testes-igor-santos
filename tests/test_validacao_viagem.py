"""RN01, RN02, RN03, RN08 e RN11: validação dos dados da viagem."""
from datetime import datetime, timezone

import pytest

from apoio import CPF_A, VIAGENS, campos_com_erro, criar, sem, viagem


def agendar(client, **campos):
    return client.post(VIAGENS, json=viagem(**campos))


# --- RN01: placa (partição de equivalência) --------------------------------------

@pytest.mark.parametrize("informada, armazenada", [
    ("ABC1234", "ABC1234"),
    ("ABC1D23", "ABC1D23"),
    ("ABC-1234", "ABC1234"),
    ("  ABC1234  ", "ABC1234"),
    (" ABC-1234 ", "ABC1234"),
])
def test_placa_valida_e_armazenada_normalizada(client, informada, armazenada):
    assert criar(client, placa=informada)["placa"] == armazenada


@pytest.mark.xfail(reason="DEF-08: placa em minúsculas é rejeitada", raises=AssertionError)
@pytest.mark.parametrize("informada, armazenada", [
    ("abc1234", "ABC1234"),
    ("abc1d23", "ABC1D23"),
    ("Abc-1234", "ABC1234"),
])
def test_placa_em_minusculas_e_convertida_para_maiusculas(client, informada, armazenada):
    assert criar(client, placa=informada)["placa"] == armazenada


@pytest.mark.parametrize("placa", [
    "",
    "AB12345",    # duas letras
    "ABCD123",    # quatro letras
    "ABC123",     # curta
    "ABC12345",   # longa
    "ABC12D3",    # letra na posição errada
    "ABC 1234",   # espaço no meio não é removido
    "ABC1234X",
])
def test_placa_fora_dos_formatos_e_rejeitada(client, placa):
    assert campos_com_erro(agendar(client, placa=placa)) == ["placa"]


# --- RN02: CPF --------------------------------------------------------------------

@pytest.mark.parametrize("cpf", ["529.982.247-25", "52998224725"])
def test_cpf_com_ou_sem_pontuacao_e_armazenado_so_com_digitos(client, cpf):
    assert criar(client, motorista_cpf=cpf)["motorista_cpf"] == CPF_A


@pytest.mark.xfail(reason="DEF-10: CPF válido com resto 10 no cálculo do dígito é rejeitado",
                   raises=AssertionError)
@pytest.mark.parametrize("cpf", [
    "12345678909",  # 1º dígito: soma 210, (210 x 10) % 11 = 10 -> 0
    "12345670240",  # 2º dígito: resto 10 -> 0
    "39053344705",  # 1º dígito: soma 221, (221 x 10) % 11 = 10 -> 0
])
def test_cpf_com_digito_verificador_zero_por_resto_10_e_aceito(client, cpf):
    assert criar(client, motorista_cpf=cpf)["motorista_cpf"] == cpf


@pytest.mark.parametrize("cpf", [
    "52998224735",   # 1º dígito verificador errado
    "52998224726",   # 2º dígito verificador errado
    "5299822472",    # 10 dígitos
    "529982247250",  # 12 dígitos
    "",
])
def test_cpf_invalido_e_rejeitado(client, cpf):
    assert campos_com_erro(agendar(client, motorista_cpf=cpf)) == ["motorista_cpf"]


@pytest.mark.xfail(reason="DEF-09: CPF com os 11 dígitos iguais é aceito", raises=AssertionError)
@pytest.mark.parametrize("cpf", ["000.000.000-00", "111.111.111-11", "99999999999"])
def test_cpf_com_todos_os_digitos_iguais_e_rejeitado(client, cpf):
    assert campos_com_erro(agendar(client, motorista_cpf=cpf)) == ["motorista_cpf"]


# --- RN03: nome, origem e destino ---------------------------------------------------

@pytest.mark.parametrize("nome, armazenado", [
    ("A", "A"),
    ("A" * 100, "A" * 100),
    ("  " + "A" * 100 + "  ", "A" * 100),  # espaços nas pontas não contam
])
def test_nome_do_motorista_dentro_dos_limites(client, nome, armazenado):
    assert criar(client, motorista_nome=nome)["motorista_nome"].strip() == armazenado


@pytest.mark.parametrize("nome", ["", "   ", "A" * 101])
def test_nome_do_motorista_fora_dos_limites_e_rejeitado(client, nome):
    assert campos_com_erro(agendar(client, motorista_nome=nome)) == ["motorista_nome"]


@pytest.mark.parametrize("campo", ["origem", "destino"])
def test_origem_e_destino_nao_podem_ser_vazios(client, campo):
    assert campos_com_erro(agendar(client, **{campo: ""})) == [campo]


@pytest.mark.parametrize("destino", ["Recife", "RECIFE", "recife"])
def test_destino_igual_a_origem_e_rejeitado_sem_distinguir_caixa(client, destino):
    assert campos_com_erro(agendar(client, origem="Recife", destino=destino)) == ["destino"]


# --- RN08: data de partida (valor-limite). Hoje = 15/06/2026 --------------------------

@pytest.mark.parametrize("data", [
    "2026-06-15",  # hoje
    "2026-06-16",
    "2026-09-12",  # hoje + 89
    pytest.param("2026-09-13",  # hoje + 90 (15 de junho + 31 de julho + 31 de agosto + 13)
                 marks=pytest.mark.xfail(reason="DEF-06: partida em exatos 90 dias é rejeitada",
                                         raises=AssertionError)),
])
def test_data_de_partida_dentro_da_janela_e_aceita(client, data):
    assert criar(client, data_partida=data)["data_partida"] == data


@pytest.mark.parametrize("data", [
    "2026-06-14",  # ontem
    "2026-09-14",  # hoje + 91
])
def test_data_de_partida_fora_da_janela_e_rejeitada(client, data):
    assert campos_com_erro(agendar(client, data_partida=data)) == ["data_partida"]


@pytest.mark.parametrize("data", ["15/06/2026", "2026-02-30", "amanhã"])
def test_data_de_partida_malformada_e_rejeitada(client, data):
    assert campos_com_erro(agendar(client, data_partida=data)) == ["data_partida"]


@pytest.mark.xfail(reason="DEF-07: 'hoje' é calculado em UTC, não em America/Recife", raises=AssertionError)
@pytest.mark.parametrize("instante_utc", [
    datetime(2026, 6, 16, 0, 0, tzinfo=timezone.utc),    # 21h00 do dia 15 em Recife
    datetime(2026, 6, 16, 2, 59, tzinfo=timezone.utc),   # 23h59 do dia 15 em Recife
])
def test_partida_hoje_e_aceita_no_fim_da_noite_de_recife(client, definir_agora, instante_utc):
    definir_agora(instante_utc)
    assert agendar(client, data_partida="2026-06-15").status_code == 201


def test_partida_ontem_e_rejeitada_logo_apos_a_meia_noite_de_recife(client, definir_agora):
    definir_agora(datetime(2026, 6, 16, 3, 0, tzinfo=timezone.utc))  # 00h00 do dia 16 em Recife
    assert campos_com_erro(agendar(client, data_partida="2026-06-15")) == ["data_partida"]


def test_partida_em_91_dias_e_rejeitada_no_fim_da_noite_de_recife(client, definir_agora):
    # 22h do dia 15 em Recife: o limite é 13/09. Em UTC já é dia 16 e o dia 14/09 estaria a 90 dias.
    definir_agora(datetime(2026, 6, 16, 1, 0, tzinfo=timezone.utc))
    assert campos_com_erro(agendar(client, data_partida="2026-09-14")) == ["data_partida"]


# --- RN11: carga perigosa exige MOPP (tabela de decisão) ------------------------------

@pytest.mark.parametrize("perigosa, mopp", [(False, False), (False, True), (True, True)])
def test_combinacoes_permitidas_de_carga_perigosa_e_mopp(client, perigosa, mopp):
    v = criar(client, carga_perigosa=perigosa, motorista_mopp=mopp)
    assert (v["carga_perigosa"], v["motorista_mopp"]) == (perigosa, mopp)


def test_carga_perigosa_com_motorista_sem_mopp_e_rejeitada(client):
    r = agendar(client, carga_perigosa=True, motorista_mopp=False)
    assert campos_com_erro(r) == ["motorista_mopp"]


@pytest.mark.xfail(reason="DEF-11: carga perigosa é aceita quando motorista_mopp é omitido",
                   raises=AssertionError)
def test_carga_perigosa_sem_informar_mopp_e_rejeitada(client):
    # RF02: motorista_mopp tem padrão false; RN11 exige true.
    assert campos_com_erro(agendar(client, carga_perigosa=True)) == ["motorista_mopp"]


# --- Seção 5: regras de validação em conjunto -------------------------------------------

@pytest.mark.parametrize("campo", [
    "tipo_veiculo", "distancia_km", "peso_carga_kg", "placa", "motorista_nome",
    "motorista_cpf", "origem", "destino", "data_partida",
])
def test_viagem_sem_campo_obrigatorio_e_rejeitada(client, campo):
    r = client.post(VIAGENS, json=sem(viagem(), campo))
    assert campos_com_erro(r) == [campo]


def test_viagem_devolve_um_erro_por_campo_invalido(client):
    r = agendar(client, peso_carga_kg=0, distancia_km=0, placa="X", motorista_cpf="1",
                motorista_nome="", origem="", data_partida="2026-06-14")
    assert sorted(campos_com_erro(r)) == sorted([
        "peso_carga_kg", "distancia_km", "placa", "motorista_cpf",
        "motorista_nome", "origem", "data_partida"])


def test_viagem_rejeitada_nao_e_gravada(client):
    campos_com_erro(agendar(client, placa="X"))
    assert client.get(VIAGENS).json()["total_itens"] == 0


@pytest.mark.parametrize("campos, campo_com_erro", [
    ({"tipo_veiculo": "MOTO"}, "tipo_veiculo"),
    ({"peso_carga_kg": 14001}, "peso_carga_kg"),
    ({"distancia_km": 3000.1}, "distancia_km"),
    ({"pracas_pedagio": 51}, "pracas_pedagio"),
])
def test_regras_da_cotacao_valem_no_agendamento(client, campos, campo_com_erro):
    assert campos_com_erro(agendar(client, **campos)) == [campo_com_erro]
