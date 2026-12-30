"""Planejamento editorial local. Nenhuma consulta de URL ou escrita no calendário."""
from datetime import date
import re
from urllib.parse import urlsplit

import oficina
from backend import editorial_local as local
from fonte_unica import FONTE_UNICA

PERFIL = FONTE_UNICA["perfil"]
PADRAO = dict(nome=PERFIL["nome"], profissao=PERFIL["profissao"],
              foco="Minha Casa, Minha Vida (MCMV)", territorio="São Paulo inteira (capital)",
              nicho=PERFIL["nicho"], publico=PERFIL["publico"],
              dor="Como sair do aluguel sem comprometer o orçamento?",
              promessa="Explicar a conta e os próximos passos sem garantir aprovação.",
              pilares="Primeiro imóvel\nOrçamento e FGTS\nVida em São Paulo")
LIMITES = {k: 200 for k in PADRAO}
LIMITES.update(publico=60, pilares=500)


def perfil(estado):
    marca = estado["marca"]
    return {**PADRAO, **estado.get("estrategia", {}),
            "publico": marca.get("publico") or PADRAO["publico"],
            "pilares": marca.get("pilares") or PADRAO["pilares"]}


def campo(dados, nome, limite):
    valor = dados.get(nome)
    if not isinstance(valor, str) or not valor.strip() or len(valor) > limite:
        raise ValueError(f"Confira {nome}. Preencha com até {limite} caracteres.")
    if "creci" in oficina.normalizar(valor).replace(" ", ""):
        raise ValueError("Registro profissional só por comando explícito na peça.")
    return valor.strip()


def salvar(estado, dados):
    valores = {k: campo(dados, k, n) for k, n in LIMITES.items()}
    oficina.diretrizes({**{k: estado["marca"][k] for k in oficina.CAMPOS_MARCA},
                       "pilares": valores["pilares"]})
    anterior = perfil(estado)
    estado["estrategia"] = valores
    for k in ("publico", "pilares"):
        estado["marca"][k] = valores[k]
        plano = estado.setdefault("oficina", {})
        if k not in plano or valores[k] != anterior[k]:
            plano[k] = valores[k]


def semanas(itens):
    grupos = {}
    for item in sorted(itens, key=lambda x: x["data_planejada"]):
        if item["peca_id"] or item["status_calendario"] != "planejado":
            continue
        try:
            semana = date.fromisoformat(item["data_planejada"]).strftime("%G-W%V")
        except ValueError:
            continue
        grupos.setdefault(semana, []).append(item)
    return {k: v[:5] for k, v in grupos.items() if len(v) >= 5}


# Correspondência editorial explícita entre IDs AF da esteira e CA da Bíblia.
# Cada linha cobre dez pautas em ordem. Nunca usar taxas de exemplos antigos.
APOIO = {f"AF-{i:03d}": f"CA-{n:03d}" for i, n in enumerate((
    85, 24, 32, 72, 9, 85, 52, 10, 40, 85,
    25, 25, 74, 90, 24, 78, 59, 20, 17, 85,
    90, 35, 60, 14, 9, 85, 74, 84, 21, 25,
    90, 23, 32, 62, 18, 35, 30, 24, 27, 40,
    42, 30, 20, 84, 65, 33, 21, 32, 72, 51,
    78, 10, 30, 61, 20, 78, 84, 38, 90, 85,
    24, 74, 85, 32, 80, 51, 32, 38, 24, 80,
    15, 47, 74, 30, 84, 63, 85, 83, 90, 84,
    90, 40, 85, 78, 36, 83, 89, 72, 25, 90
), 1)}


# O acervo repete os assuntos de AF-022 e AF-048 em outras semanas.
# Distinga a segunda decisão no texto proposto, preservando a fonte original.
ANGULOS = {
    "AF-085": ("A mudança pode esperar pelas chaves?",
               "Compare o prazo de entrega com o fim do seu aluguel. Se houver um intervalo, onde você vai morar?"),
    "AF-064": ("Depois da entrada, o que fica reservado para imprevistos?",
               "Separe o dinheiro da mudança do valor que cobriria um mês de renda menor."),
}


def gancho_seguro(item, tema):
    if item["id"] in ANGULOS:
        return ANGULOS[item["id"]][0]
    if re.search(r"\d|R\$|zona sul", item["gancho"], re.I):
        return f"{tema} • o que conferir antes de decidir?"
    return item["gancho"]


def titulo_publico(item, tema, grupo):
    gancho = gancho_seguro(item, tema)
    if grupo == "Primeiro imóvel":
        return gancho
    return f"{local.PUBLICOS[grupo][1]} • {gancho}"


def opcoes(itens, biblia, audiencia="Primeiro imóvel"):
    temas = {x["ID"]: x["Tema"] for x in biblia}
    return {k: [dict(id=x["id"], formato=x["formato"], data_planejada=x["data_planejada"],
                     apoio=APOIO[x["id"]], gancho=titulo_publico(x, temas[APOIO[x["id"]]], audiencia))
                for x in grupo]
            for k, grupo in semanas(itens).items()
            if all(APOIO.get(x["id"]) in temas for x in grupo)}


def semana(estado, itens, biblia, chave):
    grupo = semanas(itens).get(chave) if isinstance(chave, str) else None
    if not grupo:
        raise ValueError("Selecione uma semana com cinco pautas planejadas e livres.")
    m = perfil(estado)
    pilares = oficina.linhas(m["pilares"])
    temas = {x["ID"]: x for x in biblia if x.get("ID") in APOIO.values()}
    propostas = []
    for i, item in enumerate(grupo):
        pilar = pilares[i % len(pilares)]
        apoio = temas.get(APOIO.get(item["id"]))
        if not apoio:
            raise ValueError("Pauta sem correspondência na Bíblia. Revise o acervo.")
        tema = apoio["Tema"]
        audiencia = local.publico(m["publico"])
        gancho = titulo_publico(item, tema, audiencia)
        _, _, conselho, chamada = local.PUBLICOS[audiencia]
        passos = [apoio.get(f"Página {n}", "") for n in (2, 3, 4)]
        passos = [t for t in passos if t and not re.search(r"\d|R\$|zona sul|creci", t, re.I)]
        # O gancho selecionado permanece idêntico ao mostrado na prévia.
        guia = passos or [f"Confirme quais regras valem para {tema.lower()} no canal oficial."]
        if item["id"] in ANGULOS:
            guia = [ANGULOS[item["id"]][1], *guia[:1]]
        blocos = [gancho, conselho, *guia] if i%2 else [gancho, *guia, conselho]
        fechamento = [chamada, f"Anote o que precisa confirmar sobre {tema.lower()}.",
                       "Leve essa questão para a próxima conversa.",
                       f"Que informação falta para comparar as opções de {tema.lower()}?",
                       "Guarde esse roteiro para conferir antes de decidir."][i%5]
        roteiro = "\n".join(dict.fromkeys([*blocos,fechamento]))
        propostas.append(dict(titulo=gancho, formato=item["formato"], calendario_id=item["id"],
                              estrategia={"pilar": pilar, "etapa": item["fase"]},
                              briefing={"publico": m["publico"], "dor": m["dor"], "objetivo": m["promessa"]},
                              direcao=f"{m['nicho']} • {m['foco']} • revisar condições e vigência antes de usar.",
                              referencias=[f"Calendário {item['id']}", f"Bíblia {apoio['ID']} • {tema}"],
                              roteiro=roteiro, legenda=f"{gancho} {conselho} {fechamento}"))
    return propostas


def fonte(d):
    tipo = d.get("tipo")
    if tipo not in ("URL", "Texto", "PDF"):
        raise ValueError("Escolha URL, texto ou PDF.")
    ref = campo(d, "referencia", 300)
    if tipo == "URL":
        u = urlsplit(ref)
        if u.scheme != "https" or not u.hostname or u.username is not None or u.query or u.fragment or re.search(r"[\s\\?#]", ref):
            raise ValueError("Use URL HTTPS pública sem credenciais, parâmetros ou fragmento.")
    trecho = campo(d, "trecho", 1500)
    if len(trecho) < 20:
        raise ValueError("Selecione um trecho com pelo menos 20 caracteres.")
    citacao = f"{tipo} • {ref}"
    return dict(titulo="Leitura comentada • " + ref[:80], formato="Reels", referencias=[citacao],
                roteiro=f"O que essa fonte diz de fato?\nSegundo {citacao}, o trecho informado diz:\n“{trecho}”\n"
                        "O que ainda falta verificar? Confira a data e as condições no documento original.",
                direcao="Sustenta apenas a citação fornecida. Autoria, vigência e aplicação ao seu caso não foram verificadas.")


def refinar(p, d):
    novo = {k: campo(d, k, n) for k, n in (("titulo", 200), ("roteiro", 8000))}
    if all(novo[k] == p.get(k) for k in novo):
        raise ValueError("Altere o título ou o roteiro para comparar.")
    # Uma nova peça de roteiro não reutiliza aprovações, mídia, artes ou fila.
    return dict(**novo, formato=p["formato"], referencias=p["referencias"],
                briefing=p["briefing"], estrategia=p["estrategia"], derivada_de=p["id"],
                direcao="Revisão editorial independente. Revalidar fontes e materiais antes de aprovar.")
