# PoE 2, Trial of the Sekhemas. Fontes (dez/2026): urgametips.com e conquestcapped.com
def _t(s): return [tuple(l.split("|")) for l in s.strip().splitlines()]

# nome: (largura, altura, classe 0=pequeno 1=médio 2=grande)
BASES = {"Seal": (2,1,0), "Urn": (1,2,0), "Tapestry": (3,1,1), "Amphora": (1,3,1),
         "Incense": (4,1,2), "Vase": (1,4,2), "Coffer": (2,2,2)}

# texto|pequeno|médio|grande
MODS = _t("""
Resistência a Honour (%)|8-22|15-40|
Resistência máxima a Honour (%)|||2-5
Honour máximo aumentado (%)|9-30|17-45|
Vida máxima aumentada (%)|5-25||
Armadura, Evasion e ES aumentados (%)|20-70||
Honour restaurado aumentado (%)|6-29|16-45|
Restaura Honour ao matar Boss||40-150|
Restaura Honour ao venerar Shrine||25-75|
Restaura Honour ao pegar Key|||25-75
Restaura Honour ao completar sala|||10-30
Chance de ficar com 1 Honour (%)|||5-12
Monstros recebem mais dano aumentado (%)|||11-30
Monstros causam dano reduzido (%)|||6-12
Monstros com velocidade reduzida (%)|||4-7
Raros recebem dano aumentado (%)||11-30|
Raros causam dano reduzido (%)||5-10|
Bosses recebem dano aumentado (%)||11-30|
Bosses causam dano reduzido (%)||5-10|
Bônus de dano crítico contra você reduzido (%)|12-25||
Velocidade de movimento (%)|3-10||
Distância de Dodge Roll (m)|0.3-0.7||
Traps causam dano reduzido (%)|5-10||
Potência de lentidão em você reduzida (%)|8-20||
Chance de evitar Affliction (%)|||6-15
Salas extras reveladas no mapa||1-2|2-4
Quantidade de Keys aumentada (%)|6-25||
Chance de Key extra (%)|||7-16
Chance de upgrade de Key por andar (%)|||3-9
Quantidade de Relics aumentada (%)|6-20||
Sacred Water no início|30-59||
Sacred Water por sala|||11-30
Chance de Sacred Water dobrada de monstros (%)|5-15||
Chance de Sacred Water dobrada em fontes (%)|5-15||
Preços do Merchant reduzidos (%)||6-10|
Escolha extra no Merchant||1-1|
""")

UNICAS = {n: (b, e) for n, b, e in _t("""
The Burden of Leadership|Tapestry|Salas desconhecidas; Zarokh dá um anel Sekhema
The Changing Seasons|Seal|Não restaura Honour; Zarokh dá Sandstorm Visage
The Desperate Alliance|Vase|Zarokh causa +100% e recebe -75% dano; dá Against the Darkness
The Peacemaker's Draught|Amphora|Sem defesas; Zarokh dá um Djinn Barya extra
The Last Flame|Incense|Honour máximo 1, só nível 80; Zarokh dá Temporalis
The Remembered Tales|Tapestry|Sem Boons; Blessed Bonds (não dropa mais)
""")}

# nome|M=major, m=minor|efeito
BOONS = _t("""
Ahkeli's Guard|M|Imune por 1s após levar dano
All-Seeing Eye|M|Revela todo o mapa
Crystal Shard|M|Próxima Affliction vira Boon minor
Dekhara's Necklace|M|Não recebe mais Afflictions minor
Earned Honour|M|Restaura Honour ao completar sala
Garukhan's Favour|M|Ignora o primeiro dano de cada sala
Holy Water|M|Shrine dá Boon minor
Imperial Seal|M|Desativa traps (algumas podem continuar)
Orbala's Leathers|M|Revive 1x com 50% menos Honour
Raincaller|M|Dobra Sacred Water encontrada
Reparations|M|+2 Sacred Water ao levar dano
Sekhema's Cloak|M|Revive 1x com Honour cheio
Adrenaline Vial|m|30% de Honour ao entrar em sala de Boss
Assassin's Blade|m|Mata na hora até 10 monstros não-boss
Balbala's Gift|m|Próxima compra grátis
Black Pearl|m|Traps causam 50% menos dano
Chipped Dice|m|Permite renovar a loja do Merchant
Diverted River|m|Dobra Sacred Water no andar
Enchanted Urn|m|+30% efeito de Relics não únicas
Flooding Rivers|m|50% mais Sacred Water
Fountain of Youth|m|Shrine restaura Honour
Fright Mask|m|Monstros causam 20% menos dano
Glowing Orb|m|Abaixo de 20% de vida, restaura vida, ES e 50% Honour
Hare Foot|m|+40% velocidade de movimento
Honoured Challenger|m|+50% Honour restaurado
Lustrous Lacquer|m|+50% Armadura, Evasion e ES
Lustrous Pearl|m|Traps mais lentas
Mirror of Fortune|m|Duplica a próxima Key
Moment's Peace|m|Imune até completar a próxima sala
Orbala Statuette|m|+25% Honour máximo
Ornate Dagger|m|50% mais dano (você e minions)
Sanguine Vial|m|Monstros com 30% menos vida
Silver Chalice|m|Próximo Boon minor vira major
Silver Tongue|m|Merchant 50% mais barato
Scrying Crystal|m|Vê 1 sala a mais
Upward Path|m|+10% Sacred Water por sala; some ao comprar
Viscous Ichor|m|Monstros 15% mais lentos
""")

AFFLICTIONS = _t("""
Branded Balbalakh|M|Não restaura Honour
Chiselled Stone|M|Monstros petrificam
Corrosive Concoction|M|Sem Armadura, Evasion e ES
Deadly Snare|M|Traps causam dano triplo
Death Toll|M|Dano físico após 8 salas
Ghastly Scythe|M|Perder Honour encerra a Trial (3 salas)
Glass Shard|M|Próximo Boon vira Affliction minor
Orb of Negation|M|Relics não únicas sem efeito
Unassuming Brick|M|Não ganha mais Boons
Unquenched Thirst|M|Não ganha Sacred Water
Veiled Sight|M|Salas desconhecidas no mapa
Black Smoke|m|Vê 1 sala a menos
Blunt Sword|m|40% menos dano
Chains of Binding|m|Golpes aplicam Binding Chains
Costly Aid|m|Shrine dá Affliction minor
Dark Pit|m|Traps +100% dano
Deceptive Mirror|m|Nem sempre vai à sala escolhida
Dishonoured Tattoo|m|+100% dano recebido em Low Life
Exhausted Wells|m|Baús não dão Sacred Water
Fiendish Wings|m|Monstros +25% velocidade e resistem a lentidão
Forgotten Traditions|m|Relics não únicas com 50% menos efeito
Gate Toll|m|Perde 30 Sacred Water por sala
Golden Smoke|m|Recompensas desconhecidas
Haemorrhage|m|Não restaura Honour até matar o próximo boss
Honed Claws|m|Monstros causam 30% mais dano
Hungry Fangs|m|Golpes removem 5% de vida, mana e ES
Iron Manacles|m|Sem Evasion
Leaking Waterskin|m|Perde 20 Sacred Water ao levar dano
Low Rivers|m|50% menos Sacred Water
Myriad Aspersions|m|Cada Affliction traz outra minor
Purple Smoke|m|Afflictions desconhecidas
Rapid Quicksand|m|Traps mais rápidas
Red Smoke|m|Tipos de sala desconhecidos
Rusted Mallet|m|Monstros sempre empurram, e mais longe
Season of Famine|m|Merchant com 50% menos opções
Sharpened Arrowhead|m|Sem Armadura
Shattered Shield|m|50% menos ES
Spiked Exit|m|25 de dano físico por sala
Spiked Shell|m|Monstros +50% vida
Suspected Sympathiser|m|50% menos Honour restaurado
Tattered Blindfold|m|Visão reduzida e sem minimapa
Trade Tariff|m|Merchant 50% mais caro
Tradition's Demand|m|Merchant com só 1 opção
Untouchable|m|Amaldiçoado com Enfeeble
Weakened Flesh|m|25% menos Honour máximo
Winter Drought|m|Perde Sacred Water ao fim do andar
Worn Sandals|m|-30% movimento após levar golpe
""")

# Todos os outros modificadores são sufixos (fonte: poe2way.com, jogo 1.0.0)
PREFIXOS = {m[0] for m in MODS if m[0].startswith((
    "Honour máximo", "Vida máxima", "Armadura", "Honour restaurado", "Chance de ficar", "Monstros ",
    "Raros ", "Bosses ", "Velocidade de movimento", "Traps ", "Chance de Key extra",
    "Chance de upgrade", "Sacred Water no início", "Escolha extra"))}

# Tiers. Contagem por tamanho (poe2way.com), na mesma ordem de MODS.
_QTD = dict(zip([m[0] for m in MODS], map(int, "5 2 5 5 4 5 5 5 5 4 2 3 3 3 3 3 3 3 3 3 2 2 3 4 2 4 3 3 3 5 3 4 4 2 1".split())))
# Faixas conferidas na wiki (poe2wiki.net). (início do nome, classe): tiers do menor para o maior
_EXATOS = {
    ("Resistência a Honour", 0): "8-10 11-13 14-16 17-19 20-22",
    ("Resistência a Honour", 1): "15-20 21-25 26-30 31-35 36-40",
    ("Honour máximo", 0): "9-12 13-16 17-20 21-24 25-30",
    ("Honour máximo", 1): "17-20 21-24 25-30 31-35 36-45",
    ("Honour restaurado", 0): "6-10 11-15 16-20 21-24 25-29",
    ("Honour restaurado", 1): "16-20 21-24 25-29 30-34 35-45",
    ("Restaura Honour ao matar", 1): "40-59 60-79 80-99 100-119 120-150",
    ("Raros recebem", 1): "11-15 16-20 21-30",
    ("Bosses recebem", 1): "11-15 16-20 21-30",
    ("Velocidade de movimento", 0): "3-4 5-6 7-10",
}

def tiers(nome, classe, faixa):
    """(lista de (min, max) em unidades inteiras, escala, se é confirmado)."""
    escala = 10 if "." in faixa else 1
    for (inicio, c), texto in _EXATOS.items():
        if c == classe and nome.startswith(inicio):
            return [tuple(map(int, t.split("-"))) for t in texto.split()], 1, True
    lo, hi = [round(float(x) * escala) for x in faixa.split("-")]
    total = hi - lo + 1
    n = min(_QTD[nome], total)
    cortes = [lo + round(i * total / n) for i in range(n + 1)]
    return [(cortes[i], cortes[i + 1] - 1) for i in range(n)], escala, n == 1
