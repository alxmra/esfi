"""Modelo de dados do Centro Comercial, usado pelas custom actions."""

from __future__ import annotations

# Pisos. Chave igual ao nome usado nos botões de navegação do domain.yml
FLOORS = {
    "Piso -1 - Estacionamento": {
        "floor": "-1",
        "descricao": "Estacionamento coberto, recolha de carrinhos e acesso por elevador.",
        "zonas": ["Zona A (azul)", "Zona B (verde)", "Zona C (laranja)", "Carregadores EV"],
    },
    "Piso 0 - Moda": {
        "floor": "0",
        "descricao": "Entrada principal, balcão de informações e lojas de moda e calçado.",
        "zonas": ["Entrada Principal", "Balcão de Informações", "Lojas de moda"],
    },
    "Piso 1 - Tecnologia": {
        "floor": "1",
        "descricao": "Eletrónica, telecomunicações e lojas generalistas.",
        "zonas": ["Tecnologia", "Telecomunicações", "Hipermercado"],
    },
    "Piso 2 - Restauração": {
        "floor": "2",
        "descricao": "Praça de alimentação com vários restaurantes e amplas zonas de mesas.",
        "zonas": ["Praça de Alimentação", "Esplanada interior", "Zona de mesas central"],
    },
    "Piso 3 - Lazer": {
        "floor": "3",
        "descricao": "Lazer, lojas diversas (misc) e terraço panorâmico com mesas.",
        "zonas": ["Cinemas", "Lojas diversas", "Terraço com mesas"],
    },
}

# Lojas. 'categoria' alinha com a entidade `category`
STORES = {
    "Zara": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Moda feminina, masculina e criança."},
    "Bershka": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Moda jovem."},
    "Pull&Bear": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Moda casual."},
    "Primark": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Moda a baixo preço, 2 andares."},
    "Mango": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Moda feminina."},
    "Parfois": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Acessórios e bijutaria."},
    "Salsa": {"categoria": "roupa", "floor": "0", "horario": "10h-23h", "info": "Ganga e casual."},
    "Sport Zone": {"categoria": "desporto", "floor": "0", "horario": "10h-23h", "info": "Artigos de desporto."},
    "Fnac": {"categoria": "tecnologia", "floor": "1", "horario": "10h-23h", "info": "Eletrónica, livros e cultura."},
    "Worten": {"categoria": "tecnologia", "floor": "1", "horario": "10h-23h", "info": "Eletrodomésticos e eletrónica."},
    "Apple Store": {"categoria": "tecnologia", "floor": "1", "horario": "10h-22h", "info": "Produtos e suporte Apple."},
    "Rádio Popular": {"categoria": "tecnologia", "floor": "1", "horario": "10h-23h", "info": "Eletrodomésticos."},
    "Vodafone": {"categoria": "tecnologia", "floor": "1", "horario": "10h-22h", "info": "Telecomunicações."},
    "NOS": {"categoria": "tecnologia", "floor": "1", "horario": "10h-22h", "info": "Telecomunicações."},
    "Continente": {"categoria": "generalista", "floor": "1", "horario": "08h-24h", "info": "Hipermercado."},
    "Note!": {"categoria": "misc", "floor": "3", "horario": "10h-23h", "info": "Livraria e papelaria."},
    "Tiger": {"categoria": "misc", "floor": "3", "horario": "10h-23h", "info": "Decoração e diversos."},
    "Wells": {"categoria": "misc", "floor": "3", "horario": "10h-23h", "info": "Saúde, bem-estar e ótica."},
    "McDonald's": {"categoria": "restauracao", "floor": "2", "horario": "10h-24h", "info": "Fast-food."},
    "Burger King": {"categoria": "restauracao", "floor": "2", "horario": "10h-24h", "info": "Hambúrgueres."},
    "Telepizza": {"categoria": "restauracao", "floor": "2", "horario": "11h-24h", "info": "Pizzas."},
    "H3": {"categoria": "restauracao", "floor": "2", "horario": "11h-24h", "info": "Hambúrgueres gourmet."},
    "Vitaminas": {"categoria": "restauracao", "floor": "2", "horario": "11h-23h", "info": "Saladas e sumos naturais."},
}

# Comida e estabelecimentos sugeridos (entidade `food`)
FOOD_MAP = {
    "pizza": ["Telepizza"],
    "hamburgueres": ["Burger King", "H3", "McDonald's"],
    "hambúrgueres": ["Burger King", "H3", "McDonald's"],
    "sumos": ["Vitaminas"],
    "saladas": ["Vitaminas"],
}

# Facilities: descrição e localização por piso
FACILITIES = {
    "casa de banho": "Casas de banho em todos os pisos, junto aos elevadores centrais (incl. acessíveis e fraldário no Piso 2).",
    "saida_emergencia": "Saídas de emergência sinalizadas a verde no topo de cada corredor. Em caso de alarme siga a sinalética e o pessoal de segurança.",
    "saida": "Saídas regulares: Piso 0 (entrada principal) e Piso -1 (acesso ao estacionamento).",
    "entrada": "Entrada principal no Piso 0; entrada secundária pelo estacionamento no Piso -1.",
    "estacionamento": "Estacionamento no Piso -1 (zonas A/B/C). 2h grátis com compras; carregadores EV na Zona C.",
    "info": "Balcão de Informações no Piso 0, junto à entrada principal. Apoio, achados e perdidos e cadeiras de rodas.",
    "fraldário": "Fraldário no Piso 2, junto às casas de banho da praça de alimentação.",
    "elevador": "Elevadores panorâmicos no átrio central, ligam Piso -1 a Piso 3.",
    "escadas rolantes": "Escadas rolantes no átrio central entre todos os pisos.",
    "praça de alimentação": "Praça de Alimentação no Piso 2, com ampla zona de mesas e esplanada interior.",
}

# Zonas com mesas/lugares para sentar
SEATING = [
    "Praça de Alimentação (Piso 2) - zona de mesas central",
    "Esplanada interior (Piso 2)",
    "Terraço com mesas (Piso 3)",
    "Bancos de descanso junto aos elevadores em todos os pisos",
]

# Áreas com mesas e capacidade. A ocupação vive em alerts/occupancy.json
AREAS = {
    "Praça de Alimentação (Piso 2)": 80,
    "Esplanada interior (Piso 2)": 40,
    "Zona de mesas central (Piso 2)": 60,
    "Terraço com mesas (Piso 3)": 30,
}


def area_match(text: str) -> str | None:
    """Resolve o nome de uma área a partir de texto aproximado."""
    if not text:
        return None
    t = text.lower().strip()
    for name in AREAS:
        n = name.lower()
        if t == n or t in n or n in t:
            return name
    for kw, name in [
        ("praça", "Praça de Alimentação (Piso 2)"),
        ("alimenta", "Praça de Alimentação (Piso 2)"),
        ("esplanada", "Esplanada interior (Piso 2)"),
        ("central", "Zona de mesas central (Piso 2)"),
        ("terraço", "Terraço com mesas (Piso 3)"),
        ("terraco", "Terraço com mesas (Piso 3)"),
    ]:
        if kw in t:
            return name
    return None


# Catálogo de compras: artigos e preços por loja. 'imagem' é opcional
CATALOG = {
    "Fnac": {
        "descricao": "Eletrónica, livros e cultura. Piso 1.",
        "imagem": "",
        "items": [
            {"nome": "Auscultadores Bluetooth", "preco": 59.99},
            {"nome": "Coluna portátil", "preco": 39.99},
            {"nome": "Livro best-seller", "preco": 19.90},
            {"nome": "Cabo USB-C", "preco": 9.99},
            {"nome": "Cartão de oferta", "preco": 25.00},
        ],
    },
    "Worten": {
        "descricao": "Eletrodomésticos e eletrónica. Piso 1.",
        "imagem": "",
        "items": [
            {"nome": "Torradeira", "preco": 24.99},
            {"nome": "Aspirador", "preco": 89.99},
            {"nome": "Televisor 43 polegadas", "preco": 329.00},
            {"nome": "Powerbank", "preco": 19.99},
        ],
    },
    "Zara": {
        "descricao": "Moda feminina, masculina e criança. Piso 0.",
        "imagem": "",
        "items": [
            {"nome": "T-shirt", "preco": 12.95},
            {"nome": "Calças de ganga", "preco": 29.95},
            {"nome": "Casaco", "preco": 49.95},
            {"nome": "Camisa", "preco": 25.95},
        ],
    },
    "Continente": {
        "descricao": "Hipermercado. Piso 1.",
        "imagem": "",
        "items": [
            {"nome": "Cabaz de fruta", "preco": 7.49},
            {"nome": "Pack de água", "preco": 2.99},
            {"nome": "Café 250g", "preco": 3.79},
            {"nome": "Chocolate", "preco": 1.49},
        ],
    },
    "McDonald's": {
        "descricao": "Fast-food. Praça de Alimentação, Piso 2.",
        "imagem": "",
        "items": [
            {"nome": "Menu Big Mac", "preco": 8.50},
            {"nome": "McMenu CBO", "preco": 8.90},
            {"nome": "Sundae", "preco": 1.50},
            {"nome": "Batatas grandes", "preco": 3.20},
        ],
    },
}


def catalog_for(store: str) -> dict | None:
    """Devolve o catálogo de uma loja (case-insensitive)."""
    key = next((k for k in CATALOG if k.lower() == (store or "").lower()), None)
    return {"loja": key, **CATALOG[key]} if key else None


def find_item(store: str, text: str) -> dict | None:
    """Encontra um artigo de uma loja por correspondência aproximada do nome."""
    cat = catalog_for(store)
    if not cat or not text:
        return None
    t = text.lower().strip()
    for it in cat["items"]:
        n = it["nome"].lower()
        if t == n or t in n or n in t:
            return it
    return None


def stores_with_catalog() -> list[str]:
    return list(CATALOG.keys())


def stores_by(category: str | None = None, floor: str | None = None) -> list[str]:
    """Devolve nomes de lojas filtrados por categoria e/ou piso."""
    out = []
    for name, meta in STORES.items():
        if category and meta["categoria"] != category:
            continue
        if floor and meta["floor"] != floor:
            continue
        out.append(name)
    return out


def floor_by_number(num: str) -> tuple[str, dict] | tuple[None, None]:
    """Encontra um piso pelo número."""
    for name, meta in FLOORS.items():
        if meta["floor"] == num:
            return name, meta
    return None, None


def rooms_for_floor(num: str) -> list[str]:
    """Destinos navegáveis de um piso: lojas específicas e zonas."""
    name, meta = floor_by_number(num)
    if not name:
        return []
    rooms = [f"{s} (Piso {num})" for s in stores_by(floor=num)]
    rooms += [f"{z} (Piso {num})" for z in meta["zonas"]]
    return rooms
