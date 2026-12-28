"""Motor editorial: estratégia semanal personalizada + peça completa.

Motor padrão: local, determinístico, sem rede e sem despesa, identificado
honestamente como "motor-local-deterministico". Adaptador opcional Ollama
local (OLLAMA_MODEL) reescreve títulos e registra o modelo usado; falha do
adaptador não derruba a geração — cai para o motor local e registra o fato.
"""
import json
import os
import random
import re
from http.client import HTTPConnection

import compliance
import fonte_unica
import groq_client
import travas

AGENTES = [
    ("coordenador", "Coordenação", "Orquestra a semana e os gates; não publica."),
    ("estrategista", "Estratégia", "Define objetivo e justificativa de cada pauta."),
    ("roteirista", "Roteiro", "Gancho, retenção, valor e CTA por peça."),
    ("diretor-arte", "Direção de arte", "Texto visual preto e dourado, formatos 1080."),
    ("editor-video", "Edição de vídeo", "Cenas, teleprompter, legendas e capa."),
    ("compliance", "Compliance MCMV/CRECI", "9 gates; trava aprovação e publicação."),
    ("analista", "Análise de resultados", "Conversa qualificada, lead e visita."),
    ("qualificador", "Qualificação WhatsApp", "Palavra-chave, origem e próxima etapa."),
    ("qa", "QA/Operação", "Histórico, idempotência, persistência e evidências."),
    ("crescimento", "Crescimento/Vendas", "Diferenciação SaaS depois do uso diário."),
]

# tema -> (palavra-base, formato, objetivo, [(título, corpo, cena), ...])
TEMAS = [
    ("COMECO", "Reels", "Abrir conversa com quem paga aluguel e acha que precisa de muito para começar", [
        ("Sair do aluguel começa por uma conversa",
         "Você não precisa ter tudo resolvido para dar o primeiro passo. Precisa entender o seu momento, a sua renda e o que cabe na sua rotina.",
         "Imagine a volta para casa depois de um dia longo. O que faria mais diferença: morar perto do trabalho ou ganhar espaço?"),
        ("O primeiro passo não é a visita",
         "Visitar apartamento sem saber o que cabe no bolso só gera frustração. A conversa vem antes da visita.",
         "Pense no trajeto de porta a porta, inclusive nos dias em que você chega tarde."),
        ("Você não precisa juntar uma fortuna",
         "Muita gente adia o primeiro imóvel achando que precisa de uma reserva enorme. O caminho começa entendendo as opções do seu perfil.",
         "Uma mesa de trabalho também precisa de lugar. A planta ideal depende de como você usa a casa."),
    ]),
    ("FGTS", "Carrossel", "Explicar o papel do FGTS na entrada sem prometer valor", [
        ("FGTS na entrada: o que ele faz por você",
         "O saldo do FGTS pode compor a entrada do primeiro imóvel, conforme as regras vigentes e a análise da instituição. Exemplo ilustrativo, com premissas claras no carrossel: não é promessa de valor liberado.",
         "Organizar o extrato antes da conversa evita surpresa na hora de montar o plano."),
        ("Seu FGTS está parado?",
         "Quem trabalha com carteira assinada acumula saldo que pode ajudar na entrada. Exemplo ilustrativo com premissas: não é promessa, e a confirmação é sempre da instituição financeira.",
         "Conferir o saldo pelo aplicativo leva poucos minutos e muda a conversa."),
        ("Entrada não é só dinheiro guardado",
         "A entrada pode combinar recursos diferentes, e o FGTS é um deles. Exemplo ilustrativo com premissas: não é promessa de aprovação nem de valor.",
         "Antes de compartilhar documentos, verifique quem pediu e por qual canal."),
    ]),
    ("VISITA", "Stories", "Mostrar critério de visita além do decorado", [
        ("Visita real: além do decorado",
         "Decorado impressiona, mas quem decide é a rotina: luz, ruído, circulação e o caminho até a estação.",
         "Uma fita métrica na visita pode evitar surpresas na mudança."),
        ("O que eu olho numa visita",
         "Posição das janelas, prédios ao redor, barulho da rua no fim do dia e espaço de abrir a geladeira sem travar a passagem.",
         "Imagine guardar as compras, preparar o jantar e lavar a louça nessa cozinha."),
        ("A rua também faz parte do imóvel",
         "Calçada, comércio e transporte no horário real de saída do trabalho pesam tanto quanto a planta.",
         "Em São Paulo, distância no mapa não mostra a subida nem o tempo de espera."),
    ]),
    ("PROCESSO", "Carrossel", "Autoridade: como o André trabalha antes de mostrar imóvel", [
        ("Como eu trabalho antes da visita",
         "Primeiro eu entendo renda, rotina e região. Depois filtro opções que fazem sentido. Só então a gente visita, sem perda de tempo.",
         "Três perguntas guiam o começo: onde você trabalha, quem mora com você e o que não pode faltar."),
        ("Sem visita aleatória",
         "Mostrar apartamento fora do seu momento só gera cansaço. Meu trabalho é filtrar antes para a visita valer a pena.",
         "Uma anotação logo após sair do imóvel ajuda a lembrar dos detalhes que a foto não mostra."),
        ("Conversa, filtro, visita",
         "Essa é a ordem do meu atendimento. Cada etapa evita uma frustração na etapa seguinte.",
         "Separar dúvidas sobre a compra das dúvidas sobre o imóvel define o próximo passo."),
    ]),
    ("CONTA", "Carrossel", "Custo total do mês além da parcela, sem prometer valor", [
        ("A parcela cabe, mas o mês fecha?",
         "Condomínio, transporte, mercado e manutenção entram na conta do mês. Exemplo ilustrativo com premissas: não é promessa de parcela nem de aprovação.",
         "O custo da rotina pode mudar até quando a casa nova fica no mesmo bairro."),
        ("O custo que ninguém mostra no anúncio",
         "Anúncio mostra parcela. A vida real cobra condomínio, deslocamento e imprevistos. Exemplo ilustrativo com premissas: não é promessa de valor.",
         "Comparar bairros pelo trajeto de porta a porta conta mais sobre a rotina."),
        ("Planejar o mês inteiro",
         "Antes de decidir, some moradia, transporte e rotina. Exemplo ilustrativo com premissas: não é promessa, é método de planejamento.",
         "Uma planilha simples do mês evita descobrir o aperto depois da mudança."),
    ]),
    ("FAMILIA", "Reels", "Identificação com a família fictícia oficial", [
        ("E o passeio com o Bob?",
         "Personagens fictícios: Carlos, Sandra, Duda e Bob. A calçada do bairro entrou na escolha da família fictícia.",
         "Personagens fictícios: Carlos e Sandra gostaram da sala. Duda pensou no caminho para passear com Bob."),
        ("O som da rua entra na sala?",
         "Personagens fictícios: Carlos, Sandra, Duda e Bob. Uma visita tranquila deixou uma dúvida sobre o trânsito.",
         "Personagens fictícios: Sandra quis ouvir a rua no fim do dia. Carlos pensou no descanso de Duda e Bob."),
        ("Onde guardar a bicicleta?",
         "Personagens fictícios: Carlos, Sandra, Duda e Bob. A bicicleta da Duda mudou o olhar sobre a planta.",
         "Personagens fictícios: Carlos e Sandra imaginaram a entrada com a bicicleta e a caminha do Bob."),
    ]),
    ("CONVERSA", "Reels", "Fechar a semana convidando para conversa qualificada", [
        ("Comece por uma conversa",
         "Não por uma visita aleatória. Uma conversa curta organiza renda, região e momento, e a visita passa a fazer sentido.",
         "A dúvida mais útil é saber quais critérios oficiais se aplicam hoje ao seu perfil."),
        ("Sua dúvida vira plano",
         "Traga a dúvida do jeito que ela está. A conversa transforma dúvida solta em próximo passo concreto.",
         "Uma regra citada em vídeo antigo pode ter mudado. A data da informação importa."),
        ("O próximo passo é simples",
         "Você chama, a gente conversa sobre o seu momento e só visita o que fizer sentido para a sua rotina.",
         "Ouvir uma experiência ajuda a formular perguntas. Cada situação precisa ser analisada."),
    ]),
]


def _cta(keyword):
    return f"Envie {keyword} no WhatsApp para conversar sobre seu primeiro imóvel."


def _montar_peca(job_id, idx, tema, opcao, perfil, keyword):
    base, formato, objetivo, _ = tema
    titulo, corpo, cena = opcao
    cta = _cta(keyword)
    bairro = perfil.get("bairro", "São Paulo/SP")
    justificativa = (f"Objetivo: {objetivo}. Público: {perfil.get('publico','quem paga aluguel')}. "
                     f"Região de atuação: {bairro}. Formato {formato} para "
                     f"{'alcance e conversa' if formato=='Reels' else 'salvamento e aprofundamento' if formato=='Carrossel' else 'proximidade e resposta rápida'}.")
    visual = f"{titulo}\n{corpo}\n{cta}"
    if base == "FAMILIA":
        visual = f"{titulo}\nPersonagens fictícios: Carlos, Sandra, Duda e Bob.\n{cta}"
    legenda = (f"{titulo}\n\n{corpo}\n\n{cta}\n\n{compliance.IDENTIFICACAO}\n"
               f"Atendimento em {bairro}.")
    if base == "FAMILIA":
        legenda = (f"{titulo}\n\nPersonagens fictícios: Carlos, Sandra, Duda e Bob.\n{corpo}\n\n"
                   f"{cta}\n\n{compliance.IDENTIFICACAO}")
    roteiro = (f"[0-3s gancho] {titulo}\n[3-18s valor] {corpo}\n"
               f"[18-35s cena] {cena}\n[35-45s CTA] {cta}\n"
               "Teleprompter: fale olhando para a câmera, frases curtas, legenda na tela igual à fala.")
    p = dict(
        id=f"{job_id}-{idx+1}", title=titulo, body=corpo, format=formato,
        keyword=keyword, cta=cta, script=roteiro, caption=legenda,
        visual_text=visual, objective=objetivo, justification=justificativa,
        theme=base, status="revisao", version=1, approved_version=None,
        fonte_oficial="", agentes=["estrategista", "roteirista", "diretor-arte", "compliance"],
        fonte_unica_versao=fonte_unica.VERSAO,
        fonte_unica_hash=fonte_unica.hash_fonte(),
        travas_versao=fonte_unica.TRAVAS_VERSAO,
        regiao_autorizada=bairro,
    )
    p["checklist_visual"] = travas.checklist_visual(p)
    ok, faltando, gates = compliance.aprovavel(p)
    p["checks"] = gates
    p["compliance_ok"] = ok
    p["compliance_faltando"] = faltando
    return p


def _ollama_titulos(model, titulos):
    if not re.fullmatch(r"[a-zA-Z0-9._:-]+", model) or "cloud" in model.lower():
        raise ValueError("Use um modelo instalado localmente")
    prompt = ("Reescreva em português do Brasil apenas os títulos abaixo, na mesma ordem, "
              "sem números, promessas, nomes ou chamadas para ação. "
              "Retorne JSON {\"titles\": [...]}.\n" + json.dumps(titulos, ensure_ascii=False))
    payload = json.dumps(dict(model=model, stream=False, format="json", prompt=prompt)).encode()
    conn = HTTPConnection("127.0.0.1", 11434, timeout=20)
    try:
        conn.request("POST", "/api/generate", payload, {"Content-Type": "application/json"})
        resp = conn.getresponse()
        if resp.status != 200:
            raise ConnectionError("Modelo local indisponível")
        data = json.loads(resp.read(65536))
    finally:
        conn.close()
    titles = json.loads(data["response"])["titles"]
    if len(titles) != len(titulos) or not all(isinstance(t, str) and 6 <= len(t) <= 80 for t in titles):
        raise ValueError("Títulos inválidos do modelo local")
    return titles


def gerar_semana(job_id, perfil=None, semana_offset=0, count=7):
    """Retorna (pecas, registro) — registro identifica modelo e agentes."""
    perfil = perfil or {}
    rng = random.Random(f"{job_id}:{semana_offset}")
    temas = TEMAS if count == 7 else rng.sample(TEMAS, count)
    escolhidas = []
    for tema in temas:
        opcoes = tema[3]
        escolhidas.append((tema, opcoes[(semana_offset + rng.randrange(len(opcoes))) % len(opcoes)]))
    modelo = "motor-local-deterministico"
    nota_modelo = "Sem rede e sem despesa; geração local registrada."
    titulos = [op[0] for _, op in escolhidas]
    ollama = os.getenv("OLLAMA_MODEL")
    if ollama:
        try:
            novos = _ollama_titulos(ollama, titulos)
            escolhidas = [(tema, (novos[i], op[1], op[2]))
                          for i, (tema, op) in enumerate(escolhidas)]
            modelo = f"ollama-local:{ollama}"
            nota_modelo = "Títulos reescritos por modelo local; corpo do motor local."
        except Exception as exc:  # adaptador falhou: registra e segue local
            nota_modelo = f"Adaptador Ollama falhou ({type(exc).__name__}); motor local assumiu."
    pecas = []
    palavras = [
        ["COMECO","FGTS","VISITA","PROCESSO","CONTA","FAMILIA","CONVERSA"],
        ["INICIO","ENTRADA","BAIRRO","FILTRO","MES","LAR","DUVIDA"],
        ["PASSO","SALDO","RUA","ORDEM","BOLSO","BOB","PLANO"],
        ["CHAVE","EXTRATO","ROTINA","CRITERIO","ORCAMENTO","CASA","PERGUNTA"],
    ]
    semana_idx = max(0, int(semana_offset or 0))
    tokens_in = tokens_out = 0
    groq_ok = groq_falhas = 0
    groq_erros = []
    for i, (tema, opcao) in enumerate(escolhidas):
        base_idx = [t[0] for t in TEMAS].index(tema[0])
        keyword = palavras[semana_idx % len(palavras)][base_idx]
        if semana_idx >= len(palavras):
            # Sem número no texto visível: a trava T3 bloqueia número sem fonte.
            # Usa letra, não número, para diferenciar a semana.
            keyword = f"{keyword}-{chr(65 + (semana_idx - len(palavras)) % 26)}"
        if count == 1:
            # Peça avulsa precisa unicidade no banco; semana usa palavra natural pura.
            # Sufixo só com letras: dígito na palavra-chave cai na trava T3.
            _sufixo = str(job_id)[:4].upper().translate(str.maketrans("0123456789", "ABCDEFGHIJ"))
            keyword = f"{keyword}-{_sufixo}"
        opcao_final = opcao
        if groq_client.disponivel():
            try:
                dados, uso = _groq_peca(tema, opcao, perfil, keyword)
                _candidata = _montar_peca(job_id, i, tema,
                                          (dados["titulo"], dados["corpo"], dados["cena"]),
                                          perfil, keyword)
                _ok, _faltando, _gates = compliance.aprovavel(_candidata)
                if not _ok:
                    dados, uso = _groq_peca(tema, opcao, perfil, keyword, retry=True)
                    _candidata = _montar_peca(job_id, i, tema,
                                              (dados["titulo"], dados["corpo"], dados["cena"]),
                                              perfil, keyword)
                    _ok, _faltando, _gates = compliance.aprovavel(_candidata)
                    if not _ok:
                        raise ValueError(f"Compliance bloqueou {tema[0]}: {_faltando}")
                opcao_final = (dados["titulo"], dados["corpo"], dados["cena"])
                tokens_in += uso["tokens_in"]; tokens_out += uso["tokens_out"]
                modelo = f"groq:{uso['modelo']}"
                groq_ok += 1
            except Exception as exc:
                groq_falhas += 1
                groq_erros.append(f"{tema[0]}: {exc}")
                nota_modelo = f"Groq falhou em peça ({exc}); fallback local rotulado assumiu essa peça."
        pecas.append(_montar_peca(job_id, i, tema, opcao_final, perfil, keyword))
    if groq_ok:
        nota_modelo = (f"Groq real peça por peça: {groq_ok} ok, {groq_falhas} fallback local. "
                       "Custo registrado 0 no plano gratuito/limites.")
        if groq_erros:
            nota_modelo += " Falhas: " + " | ".join(groq_erros[:3])
    elif groq_falhas:
        modelo = "motor-local-deterministico (fallback rotulado)"
    registro = dict(modelo=modelo, nota_modelo=nota_modelo,
                    **fonte_unica.registro(),
                    tokens_in=tokens_in, tokens_out=tokens_out, custo_usd=0.0,
                    semana=semana_idx + 1,
                    agentes=[a[0] for a in AGENTES],
                    estrategia=[dict(tema=t[0], objetivo=t[2]) for t in temas])
    return pecas, registro


def _groq_peca(tema, opcao, perfil, keyword, retry=False):
    base, formato, objetivo, _ = tema
    # Sem número de documento no prompt: o filtro de dados pessoais da Groq
    # barrou peças com o CRECI (HTTP 400 PII filter). A identificação completa
    # continua na legenda e na arte, fora do prompt.
    prompt = (
        "Contexto compacto: corretor de imóveis em São Paulo/SP, MCMV, "
        f"público {perfil.get('publico','quem paga aluguel')}, "
        f"região {perfil.get('bairro','São Paulo/SP')}. Tema {base}, formato {formato}, "
        f"objetivo: {objetivo}. Palavra-chave fixa: {keyword}. "
        "Crie UMA peça com gancho forte, dor concreta, valor prático e cena falável. "
        "Proibido prometer aprovação, taxa, subsídio, valor liberado, entrada zero ou viralização. "
        "Sem números, preços ou regras sem fonte. Se citar Carlos/Sandra/Duda/Bob, inclua 'personagens fictícios'. "
        'JSON exato com chaves titulo, corpo e cena. '
        f"Referência local, reescreva melhor sem copiar: {opcao[0]} | {opcao[1]}"
    )
    if retry:
        prompt += (" Reescreva sem usar nenhuma destas palavras: aprovado, aprovada, "
                   "garantido, garantia, certeza, certo, liberado, fácil, sem erro.")
    dados, uso = groq_client.completar(prompt)
    if set(dados) != {"titulo", "corpo", "cena"}:
        raise ValueError("JSON Groq fora do esquema")
    titulo, corpo, cena = (str(dados[k]).strip() for k in ("titulo", "corpo", "cena"))
    # O Groq escreve mais longo que o motor local. Em vez de rejeitar a peça
    # e cair no fallback, aceita o texto maior e corta no limite útil.
    titulo = titulo[:90]
    corpo = corpo[:700]
    cena = cena[:400]
    if not (6 <= len(titulo) and 40 <= len(corpo) and 20 <= len(cena)):
        raise ValueError("JSON Groq com tamanhos inválidos")
    return {"titulo": titulo, "corpo": corpo, "cena": cena}, uso
