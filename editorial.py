"""Editorial determinístico local: 7 temas, 3 opções por tema, sem promessa
de aprovação, taxa, subsídio ou viralização. Motor local determinístico."""
from uuid import uuid4

AGENTES = [
    ("estrategista", "Estrategista", "Define a pauta da semana e os temas"),
    ("roteirista", "Roteirista", "Escreve títulos, corpo, roteiro e legenda"),
    ("diretor-arte", "Diretor de Arte", "Define o texto visual e o formato da arte"),
    ("compliance", "Compliance", "Valida os 9 gates antes de qualquer aprovação"),
    ("qa", "QA", "Registra tentativas, etapas e persistência atômica"),
]

IDENT = "André Fernandes | Corretor de Imóveis | CRECI 265764-F"
FICTICIOS = "Personagens fictícios: a família desta série é fictícia e serve apenas para ilustrar situações do dia a dia."

TEMAS = [
    ("COMECO", "Começo", "Ajudar quem paga aluguel a organizar o começo do primeiro imóvel.", [
        ("O começo cabe no seu bolso", "Antes de procurar um imóvel, vale organizar a vida financeira com calma: entender entradas, parcelas e documentos ajuda a conversar com mais segurança.", "Organização financeira na mesa da cozinha."),
        ("Um lar começa com um plano", "Um plano simples organiza o caminho: definir bairro, tamanho e rotina da família antes de visitar imóveis evita decisões por impulso.", "Família planejando o lar com um caderno."),
        ("Primeiro imóvel, passo a passo", "O caminho até o primeiro imóvel tem etapas: conhecer o bairro, conversar com um corretor e entender cada documento com calma.", "Mapa do bairro com anotações à mão."),
    ]),
    ("FGTS", "FGTS", "Explicar o FGTS com calma, sem prometer resultado.", [
        ("FGTS pode fazer parte do plano", "Quem trabalha com carteira assinada pode usar o FGTS na compra do primeiro imóvel, seguindo as regras do programa Minha Casa, Minha Vida.", "Carteira de trabalho e anotações sobre o FGTS."),
        ("Seu FGTS, explicado sem pressa", "O FGTS é um direito de quem trabalha com carteira assinada. Entender como ele funciona ajuda a planejar a compra com mais clareza.", "Conversa calma sobre direitos do trabalhador."),
        ("Planejar com o FGTS em mente", "Incluir o FGTS no planejamento é um passo de organização. Cada situação é analisada conforme as regras vigentes do programa.", "Planejamento mensal com o FGTS em mente."),
    ]),
    ("VISITA", "Visita", "Ensinar o que observar em uma visita ao imóvel.", [
        ("Visitar é conhecer de verdade", "Na visita, observe luz, ventilação, vizinhança e rotina do bairro. Anote dúvidas e converse com o corretor sobre cada detalhe.", "Visita a um apartamento com luz da tarde."),
        ("A visita que responde dúvidas", "Leve uma lista de perguntas para a visita: transporte, comércio, escolas e silêncio do bairro fazem parte da decisão.", "Lista de perguntas na mão durante a visita."),
        ("Olhar atento na hora da visita", "Um olhar atento percebe o que foto não mostra: conservação, cheiros, barulho e o movimento da rua em horários variados.", "Olhar atento aos detalhes do imóvel."),
    ]),
    ("PROCESSO", "Processo", "Explicar as etapas da compra com calma.", [
        ("Do interesse à entrega das chaves", "O processo de compra tem etapas claras: proposta, análise de documentos, contrato e registro. Cada etapa pede atenção e calma.", "Documentos organizados sobre a mesa."),
        ("Documentos organizados, caminho leve", "Manter documentos organizados facilita cada etapa da compra. Uma lista simples ajuda a acompanhar o que já foi entregue.", "Pasta com documentos organizados."),
        ("Cada etapa, explicada com calma", "Entender cada etapa antes de assinar traz tranquilidade. Pergunte sempre que surgir uma dúvida sobre o processo.", "Conversa sobre as etapas da compra."),
    ]),
    ("CONTA", "Conta", "Ajudar a comparar aluguel e compra com realismo.", [
        ("Aluguel ou parcela: faça a conta", "Comparar aluguel e parcela pede calma: considere custos fixos, rotina e planos de longo prazo antes de decidir.", "Calculadora e contas do mês sobre a mesa."),
        ("O peso do aluguel no mês", "Quem paga aluguel conhece o peso desse custo no mês. Organizar as contas é o começo de qualquer planejamento de compra.", "Contas do mês organizadas em um caderno."),
        ("Planejar o mês com o lar em mente", "Um planejamento mensal simples mostra para onde vai o dinheiro e ajuda a organizar o sonho da casa própria com realismo.", "Planejamento mensal com o lar em mente."),
    ]),
    ("FAMILIA", "Família", "Contar histórias da família fictícia oficial, sempre identificada.", [
        ("A família Carlos e Sandra", "Carlos e Sandra conversam sobre o primeiro imóvel da família enquanto Duda brinca com Bob, o cachorro de coleira azul. Personagens fictícios: a história ilustra situações do dia a dia.", "Família fictícia conversando na sala."),
        ("Duda e Bob na casa nova", "Duda imagina o quarto novo e Bob, o cachorro de coleira azul, já escolheu o canto do quintal. Personagens fictícios: a história ilustra situações do dia a dia.", "Criança e cachorro imaginando a casa nova."),
        ("Um lar para Carlos, Sandra e Duda", "Carlos, Sandra e Duda sonham com um lar com espaço para brincar e receber a família. Personagens fictícios: a história ilustra situações do dia a dia.", "Família fictícia sonhando com o novo lar."),
    ]),
    ("CONVERSA", "Conversa", "Convidar para uma conversa aberta com o corretor.", [
        ("Conversa aberta sobre o primeiro lar", "Uma conversa aberta com um corretor ajuda a entender o caminho: dúvidas sobre documentos, bairros e etapas fazem parte do começo.", "Conversa aberta em um café do bairro."),
        ("Pergunte sem pressa", "Toda dúvida merece resposta com calma. Perguntar sobre o processo é parte natural de quem compra o primeiro imóvel.", "Perguntas anotadas antes da conversa."),
        ("Comece pela conversa", "O começo pode ser uma conversa: entender o momento da família e os próximos passos, sem pressa e sem compromisso.", "Conversa inicial sobre o primeiro lar."),
    ]),
]


def _cta(keyword):
    return f"Envie {keyword} no WhatsApp para conversar com André Fernandes"


def _montar_peca(job, idx, tema, opcao, perfil, keyword):
    title, body, cena = opcao
    if not keyword:
        keyword = f"{tema[0]}-S1-{uuid4().hex[:8].upper()}"
    cta = _cta(keyword)
    caption = f"{title}\n\n{body}\n\n{cta}\n\n{IDENT}\n{FICTICIOS}"
    script = f"Olá, aqui é André Fernandes, corretor de imóveis. {body} {cta} {IDENT}"
    visual_text = f"{title}\n{body}\n{cta}\n{IDENT}\n{FICTICIOS}"
    return {
        "id": uuid4().hex,
        "title": title,
        "body": body,
        "format": "Carrossel" if idx % 2 == 0 else "Reels",
        "keyword": keyword,
        "cta": cta,
        "script": script,
        "caption": caption,
        "visual_text": visual_text,
        "objective": tema[2],
        "justification": f"Tema {tema[1]}: {tema[2]} Cena: {cena}",
        "theme": tema[0],
        "status": "revisao",
        "version": 1,
        "fonte_oficial": "",
        "agentes": [a[0] for a in AGENTES],
    }


def _ollama_titulos(tema):
    return [o[0] for o in tema[3]]


def gerar_semana(job_id, perfil=None, semana_offset=0, count=7):
    perfil = perfil or {}
    temas = TEMAS[:count] if count in (1, 7) else TEMAS
    pecas = []
    for idx, tema in enumerate(temas):
        opcao = tema[3][semana_offset % len(tema[3])]
        keyword = f"{tema[0]}-S{semana_offset + 1}-{str(job_id)[:8].upper()}"
        pecas.append(_montar_peca(job_id, idx, tema, opcao, perfil, keyword))
    registro = {
        "modelo": "motor-local-deterministico",
        "nota_modelo": "Motor local determinístico, sem modelo externo.",
        "agentes": [a[0] for a in AGENTES],
        "estrategia": {
            "semana_offset": semana_offset,
            "count": count,
            "temas": [t[0] for t in temas],
            "publico": perfil.get("publico", ""),
            "bairro": perfil.get("bairro", ""),
        },
    }
    return pecas, registro
