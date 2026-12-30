"""Regras editoriais locais. Os títulos recuperados são referências, nunca prova financeira."""
from collections import Counter
from functools import lru_cache
from oficina import normalizar

TEMAS = {
    "Primeiro imóvel": ("O que precisa caber na sua rotina?", "Escolha uma tarefa de todo dia e refaça o trajeto a partir do prédio.", "Um endereço perto do trabalho pode ficar longe da escola."),
    "Organização financeira": ("O que sobra depois da mudança?", "Anote moradia, transporte, mercado e uma reserva para imprevistos.", "Inclua condomínio e manutenção na mesma conta da parcela."),
    "FGTS": ("Saldo disponível significa saldo liberado?", "Confira o extrato e leve suas dúvidas ao agente financeiro.", "Antes de contar com o saldo na entrada, confirme as regras para seu caso."),
    "Minha Casa Minha Vida": ("Qual informação vale para a sua família?", "Reúna os comprovantes de quem vai compor a renda.", "Peça uma simulação atualizada e confira as condições no canal oficial."),
    "Renda variável": ("E quando o mês é mais fraco?", "Separe gastos do trabalho e despesas de casa.", "Use também um mês de receita baixa para testar o orçamento."),
    "Escolha do bairro": ("Como é voltar para casa à noite?", "Faça o percurso no horário em que você costuma voltar.", "Confira a caminhada desde o ponto de ônibus até o portão."),
    "Documentação": ("Os dados dos documentos conferem?", "Compare nome e endereço nos comprovantes.", "Peça uma lista atualizada antes de enviar qualquer arquivo."),
    "Transporte e mobilidade": ("É perto do metrô ou da entrada da estação?", "Cronometre o caminho a pé, incluindo as travessias.", "Some a espera e as baldeações ao tempo de viagem."),
    "Pronto ou na planta": ("Quando você precisa das chaves?", "Coloque a data de mudança ao lado do prazo previsto no contrato.", "Considere as despesas de moradia até a entrega."),
    "Visita ao imóvel": ("A sua mesa passa pela porta?", "Leve as medidas dos móveis e confira as passagens.", "Observe também os pontos de tomada e a abertura das janelas."),
    "Custos após a compra": ("O que vem junto com a primeira conta?", "Peça uma estimativa do condomínio e verifique o que está incluído.", "Separe os custos da mudança das despesas que voltam todo mês."),
    "Simulação e crédito": ("A proposta tem a mesma condição da simulação?", "Compare prazo, seguros e custo efetivo total.", "A simulação é uma referência. A decisão depende da análise do banco."),
}
PUBLICOS = {
    "Aluguel": ("aluguel", "Antes de devolver as chaves", "Veja quando termina o contrato de locação e se há multa de saída.", "Anote a data em que o aluguel termina."),
    "Autônomo": ("autonom", "Quem trabalha por conta própria", "Guarde os registros de recebimento e separe o faturamento da renda pessoal.", "Confira quais comprovantes o banco aceita."),
    "Renda variável": ("variavel", "No mês de menor renda", "Compare um mês bom com outro de poucas entradas.", "Teste a conta com o menor valor disponível."),
    "Primeiro imóvel": ("primeir", "Na primeira compra", "Peça uma explicação por escrito sobre cada etapa antes de assinar.", "Leve a dúvida mais importante à próxima visita."),
    "Localização": ("localiza", "Entre dois endereços", "Compare o tempo de porta a porta num dia útil.", "Qual trajeto vale testar primeiro?"),
    "Documentação": ("document", "Com os papéis em mãos", "Confira datas de emissão e divergências de cadastro.", "Marque o que falta atualizar."),
}
FORMATOS = ("Reel","Carrossel","Estático","Story")


def publico(texto):
    s = normalizar(texto)
    return next((nome for nome,(termo,*_) in PUBLICOS.items() if termo in s), "Primeiro imóvel")


@lru_cache(maxsize=4096)
def termos(t):
    return {x for x in normalizar(t).split() if len(x)>3 and x not in {"para","como","mais","antes","depois","sobre"}}


def recuperar(tema, biblia):
    busca = termos(tema)
    def score(r):
        return 3*len(busca & termos(r["Tema"])) + len(busca & termos(r.get("Gancho / capa","")))
    ordem = sorted(biblia,key=score,reverse=True)
    return [r for r in ordem[:3] if score(r)]


def recomendacao(estado):
    votos = Counter()
    for f in estado.get("preferencias_editoriais",{}).values():
        votos[f["estilo"]] += 1
    return votos.most_common(1)[0][0] if votos else "pergunta"


def criar(d, estado, biblia):
    tema, grupo, formato = (d.get(k) for k in ("tema","publico","formato"))
    if tema not in TEMAS or grupo not in PUBLICOS or formato not in FORMATOS:
        raise ValueError("Escolha tema, público e formato disponíveis.")
    pergunta,acao,exemplo=TEMAS[tema]
    _,contexto,orientacao,cta=PUBLICOS[grupo]
    refs=recuperar(tema,biblia)
    estilo=d.get("estilo") or recomendacao(estado)
    if estilo not in ("pergunta","exemplo"):
        raise ValueError("Escolha o tipo de abertura.")
    titulo=f"{contexto} • {pergunta if estilo=='pergunta' else exemplo}"
    meio=exemplo if estilo=="pergunta" else pergunta
    if formato=="Carrossel":
        partes=[titulo,meio,orientacao,acao,cta]
    elif formato=="Story":
        partes=[titulo,acao,"Enquete • Já conferiu ou ainda precisa verificar?",cta]
    elif formato=="Estático":
        partes=[titulo,acao]
    else:
        partes=[titulo,orientacao,meio,acao,cta]
    return dict(titulo=titulo,formato=formato,roteiro="\n".join(partes),
                paginas=[dict(titulo=t if i==0 else "",texto=t if i else "") for i,t in enumerate(partes)]
                        if formato in ("Story","Carrossel") else [],
                legenda=f"{tema} • {orientacao} {acao} {cta}",
                briefing=dict(publico=grupo,tema=tema),estilo=estilo,
                referencias=[f"Bíblia {r['ID']} • {r['Tema']}" for r in refs],
                direcao="Motor local por regras. Revisar fontes, direitos e vigência antes de aprovar.",
                motor="local-v1")
