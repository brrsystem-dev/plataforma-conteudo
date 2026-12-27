"""Fonte única versionada: perfil, família, marca e regras anti-alucinação.

Toda geração e validação lê daqui. Mudou fato oficial -> sobe VERSAO e o
histórico passa a registrar a nova versão/hash; peça antiga não é reescrita.
Nenhum segredo aqui.
"""
import hashlib
import json

VERSAO = "fonte-unica-2026.12.26.2"
TRAVAS_VERSAO = "travas-anti-alucinacao-1.0"

FONTE_UNICA = {
    "versao": VERSAO,
    "perfil": {
        "nome": "André Fernandes",
        "profissao": "Corretor de Imóveis",
        "creci": "CRECI 265764-F",
        "identificacao": "André Fernandes | Corretor de Imóveis | CRECI 265764-F",
        "cidade": "São Paulo/SP",
        "nicho": "primeiro imóvel / Minha Casa, Minha Vida",
        "publico": "quem paga aluguel e tem FGTS",
        "tom": "consultivo, sem pressão, sem promessa",
    },
    "marca": {
        "cores": {"preto": "#000000", "dourado": "#C9A227", "branco": "#F5F2EB"},
        "logo_oficial": None,          # pendente de André; nunca inventar
        "foto_oficial": None,          # pendente de André; nunca inventar
        "logo_mcmv": None,             # só arquivo fornecido por André, só post do programa
        "formatos": ["1080x1350", "1080x1920"],
    },
    "familia": {
        "ficticia": True,
        "rotulo_obrigatorio": "personagens fictícios",
        "membros": {
            "carlos": {"papel": "pai", "travas": ["sem óculos"]},
            "sandra": {"papel": "mãe", "travas": ["cabelo preso"]},
            "duda": {"papel": "filha", "travas": ["cabelo longo liso ondulado",
                                                  "idade aparente da ficha"]},
            "bob": {"papel": "cachorro", "travas": ["pequeno", "claro",
                                                    "coleira azul"]},
        },
        "referencias": "acervo/FAMILIA-OFICIAL.md",
    },
    "regras": [
        "IA propõe, André decide; nada aprovado/agendado/publicado sem ele.",
        "Sem promessa de aprovação, taxa, subsídio, valor liberado ou viralização.",
        "Número só com fonte oficial vigente datada ou exemplo ilustrativo rotulado com premissas e ressalva.",
        "Não inventar imóvel, preço, bairro, taxa, subsídio, aprovação, logo ou depoimento.",
        "Família fictícia identificada; identidade travada nas fichas oficiais.",
        "CTA único de WhatsApp, palavra natural curta, idêntico em arte/legenda/roteiro.",
        "Histórico com modelo, tokens, custo e versão da fonte única.",
        "Sem dado real enquanto acesso aberto; segredo só em variável de ambiente.",
    ],
    "regioes_autorizadas": ["sao paulo", "sp"],
}


def hash_fonte():
    bruto = json.dumps(FONTE_UNICA, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(bruto).hexdigest()[:16]


def registro():
    return {"fonte_unica_versao": VERSAO, "fonte_unica_hash": hash_fonte(),
            "travas_versao": TRAVAS_VERSAO}
