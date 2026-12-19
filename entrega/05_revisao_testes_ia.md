# Revisão dos testes gerados por IA

**Arquivo:** `revisao_ia/test_gerado_por_ia.py` · **Parecer: mudanças solicitadas.** O arquivo não deve ser incorporado como está.

Os 8 testes passam, mas isso diz pouco sobre o sistema: 2 exigem um comportamento errado, 4 não verificam o que o nome promete, 1 depende de outro teste e só 1 é aceitável. Nenhum dos 18 defeitos da versão 1.3 é detectado.

| Teste | Decisão | Problema principal |
|---|---|---|
| `test_frete_carreta_carga_perigosa` | Mudar | Oráculo errado: consagra o DEF-01 |
| `test_criar_viagem` | Mudar | Asserção aceita sucesso e falha |
| `test_listar_viagens_retorna_a_viagem_criada` | Mudar | Depende de outro teste |
| `test_cancelar_viagem_em_transito` | Mudar | Oráculo errado: consagra o DEF-12 |
| `test_placas_validas` | Remover e reescrever | Não testa placas e engole as falhas |
| `test_cpf_valido_e_aceito` | Remover e reescrever | Substitui por mock a função que deveria testar |
| `test_peso_maximo_carreta` | Mudar | Passa pelo motivo errado |
| `test_tipo_veiculo_invalido` | Aceitar | Só um ajuste menor |

## Problemas do arquivo inteiro

- **Isolamento.** O `client` é global e o repositório nunca é limpo, então as viagens de um teste ficam para os seguintes. *Correção:* usar a fixture `client` do `conftest.py`.
- **Determinismo.** `VIAGEM_BASE` usa `date.today()`, que segue o fuso da máquina, e é calculado na importação. *Correção:* relógio fixo por `app.relogio.agora_utc` e datas literais.
- **Oráculo.** Nenhum valor esperado mostra de onde veio. *Correção:* citar a regra e a conta ao lado da asserção.

## Teste a teste

### 1. `test_frete_carreta_carga_perigosa` — mudar
**Oráculo.** O valor `"900.00"` é a resposta atual do sistema: (490 + 260) × 1,20. Pela RN06, o adicional incide só sobre a distância: 490 × 1,20 + 260 = **848,00**. O teste protege o defeito: quando o DEF-01 for corrigido, ele vai falhar e acusar a correção.
```python
@pytest.mark.xfail(reason="DEF-01: adicional de carga perigosa incide também sobre carga e descarga")
def test_frete_carreta_carga_perigosa(client):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo="CARRETA", distancia_km=100, carga_perigosa=True))
    assert r.status_code == 200
    assert r.json()["frete_minimo"] == "848.00"  # 4,90 x 100 x 1,20 + 260
```

### 2. `test_criar_viagem` — mudar
**Asserção.** `in (200, 201, 422)` aceita tanto o sucesso quanto a rejeição. Se a API recusasse toda viagem válida, o teste passaria. A RF02 define **201**. Também não confere o corpo.
```python
def test_criar_viagem(client):
    r = client.post(VIAGENS, json=viagem(tipo_veiculo="CARRETA", distancia_km=500, peso_carga_kg=20000))
    assert r.status_code == 201
    corpo = r.json()
    assert corpo["status"] == "AGENDADA"
    assert corpo["frete_minimo"] == "2710.00"  # 4,90 x 500 + 260
    assert client.get(f"{VIAGENS}/{corpo['id']}").json() == corpo
```

### 3. `test_listar_viagens_retorna_a_viagem_criada` — mudar
**Isolamento.** Só passa se `test_criar_viagem` rodar antes. Executado sozinho, **falha**:
```
$ pytest "revisao_ia/test_gerado_por_ia.py::test_listar_viagens_retorna_a_viagem_criada"
1 failed
```
Também falha se a ordem mudar ou se outro teste criar viagens antes. **Asserção:** confere só a quantidade, não se a viagem listada é a criada.
```python
def test_listar_viagens_retorna_a_viagem_criada(client):
    criada = criar(client)
    corpo = client.get(VIAGENS).json()
    assert corpo["total_itens"] == 1
    assert corpo["itens"] == [criada]
```

### 4. `test_cancelar_viagem_em_transito` — mudar
**Oráculo.** Espera 200 e `CANCELADA`, mas a RN09 diz que só viagens `AGENDADA` podem ser canceladas. O esperado é **409**, sem mudança de status. Protege o DEF-12. **Asserção:** não confere se a criação e a ida para `EM_TRANSITO` funcionaram.
```python
@pytest.mark.xfail(reason="DEF-12: viagem EM_TRANSITO pode ser cancelada")
def test_cancelar_viagem_em_transito(client):
    v = criar_com_status(client, "EM_TRANSITO")
    campos_com_erro(mudar_status(client, v["id"], "CANCELADA"), status=409)
    assert client.get(f"{VIAGENS}/{v['id']}").json()["status"] == "EM_TRANSITO"
```

### 5. `test_placas_validas` — remover e reescrever
É o pior caso, porque **não pode falhar por nenhuma asserção**:
- a variável `placa` nunca é enviada;
- a rota usada é a de cotação, que nem tem placa;
- `except AssertionError: pass` descarta qualquer falha;
- `AB12345` está na lista de válidas, mas é inválida pela RN01.

Com isso, o DEF-08 (placa em minúsculas) passa despercebido, embora `abc1d23` esteja na lista.
```python
@pytest.mark.parametrize("placa, armazenada", [
    ("ABC1234", "ABC1234"),
    ("ABC1D23", "ABC1D23"),
    pytest.param("abc1d23", "ABC1D23",
                 marks=pytest.mark.xfail(reason="DEF-08: placa em minúsculas é rejeitada")),
])
def test_placas_validas(client, placa, armazenada):
    assert criar(client, placa=placa)["placa"] == armazenada

def test_placa_invalida(client):
    assert campos_com_erro(client.post(VIAGENS, json=viagem(placa="AB12345"))) == ["placa"]
```

### 6. `test_cpf_valido_e_aceito` — remover e reescrever
- **Mock indevido.** `cpf_valido` é trocada por uma função que sempre devolve `True`. O teste verifica o mock, não a regra.
- **Dado errado.** `123.456.789-00` é um CPF **inválido**; os dígitos corretos são 09.
- **Asserção fraca.** `!= 422 or ...` aceita 409, 500 ou um 422 de qualquer outro campo.

```python
def test_cpf_valido_e_aceito(client):
    assert criar(client, motorista_cpf="529.982.247-25")["motorista_cpf"] == "52998224725"

def test_cpf_com_digito_errado_e_rejeitado(client):
    r = client.post(VIAGENS, json=viagem(motorista_cpf="123.456.789-00"))
    assert campos_com_erro(r) == ["motorista_cpf"]
```

### 7. `test_peso_maximo_carreta` — mudar
**Asserção.** Verifica só o 422, sem conferir o campo, e há outros dois motivos para esse 422:
- **CPF, já hoje.** `390.533.447-05` é válido, mas o sistema o rejeita por causa do DEF-10. O teste passaria mesmo com peso de 100 kg.
- **Data, em breve.** `2026-12-20` é fixa. A partir de 21/12/2026 ela estará no passado e também causará 422.

Resposta obtida com o relógio em 22/12/2026 e peso **válido** de 100 kg:
```
{"erros": [{"campo": "motorista_cpf", "mensagem": "CPF inválido"},
           {"campo": "data_partida", "mensagem": "A data de partida não pode estar no passado"}]}
```
**Cobertura.** O nome fala em peso máximo, mas só testa 33.001. Faltou o valor 33.000, que revelaria o DEF-03.
```python
@pytest.mark.parametrize("peso, aceito", [
    (32999, True),
    pytest.param(33000, True,
                 marks=pytest.mark.xfail(reason="DEF-03: peso igual à carga máxima é rejeitado")),
    (33001, False),
])
def test_peso_maximo_carreta(client, peso, aceito):
    r = client.post(VIAGENS, json=viagem(tipo_veiculo="CARRETA", peso_carga_kg=peso))
    if aceito:
        assert r.status_code == 201
    else:
        assert campos_com_erro(r) == ["peso_carga_kg"]
```

### 8. `test_tipo_veiculo_invalido` — aceitar
Entrada, código e campo estão corretos, e o teste não depende de estado nem de data. Ajuste menor: trocar `erros[0]` por uma verificação da lista inteira, que não depende da ordem e acusa erros a mais.
```python
def test_tipo_veiculo_invalido(client):
    r = client.post(COTACOES, json=cotacao(tipo_veiculo="CAMINHONETE"))
    assert campos_com_erro(r) == ["tipo_veiculo"]
```

## Verificação

- Contra uma cópia do sistema com os 18 defeitos corrigidos, os testes 1 e 4 do arquivo original **falham**, o que confirma o oráculo errado.
- As versões corrigidas estão em `tests/test_revisao_ia_corrigido.py` e passam nessa mesma cópia.

## Lição para o time

O pedido feito à IA ("cobrindo cotação, viagens e status") não mencionava a especificação, e dois valores esperados descrevem o que o sistema faz, não o que deveria fazer. Para os próximos: fornecer a especificação, exigir a conta de cada valor esperado, rodar cada teste isolado e confirmar que ele falha quando a regra é quebrada.
