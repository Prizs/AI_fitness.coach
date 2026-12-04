path = "backend/app/routers/coach.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Fix _build_safe_nutrition to never suggest avena or dairy when allergic
old_safe_nut = """    if is_weight_loss:
        # PLAN ORIENTADO A DFICIT CALRICO Y PRDIDA DE GRASA CORPORAL
        return {
            "meta_nutricional": "Déficit Calórico Moderado (Pérdida de Grasa & Masa Corporal)",
            "desayuno": f"{breakfast_protein}, 1 arepa delgada de maíz pequeña (50g) o 3 cdas de avena en hojuelas con agua y café o té negro sin azúcar. [Déficit controlado: ~340 kcal, saciante y bajo en azúcares].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1/2 taza de arroz blanco o batata al vapor (porción controlada) y abundante ensalada verde fresca (lechuga, tomate, pepino) con limón y 1 cdta de aceite de oliva o aguacate. [~430 kcal, alto en proteína y fibra].",
            "cena": f"{dinner_protein}{dairy_extra}, ensalada tibia de vegetales al vapor (calabacín, brócoli y zanahoria) con 1/4 de aguacate criollo. Libre de harinas refinadas nocturnas para facilitar la oxidación de grasas. [~290 kcal]."
        }
    elif is_hypertrophy:
        # PLAN ORIENTADO A SUPERVIT Y AUMENTO DE MASA MUSCULAR
        return {
            "meta_nutricional": "Superávit Calórico Controlado (Hipertrofia Muscular)",
            "desayuno": f"{breakfast_protein}, 1 arepa mediana rellena, 1 cambur maduro y café con leche descremada o avena con leche. [Superávit energético: ~540 kcal, 32g proteína].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1.5 tazas de arroz blanco con caraotas negras, tajadas de plátano asado y ensalada fresca con aguacate. [~720 kcal, 48g proteína].",
            "cena": f"{dinner_protein}{dairy_extra}, 1 taza de batata cocida o 1 arepa asada mediana y ensalada verde fresca. [~480 kcal, 36g proteína]."
        }
    else:
        # PLAN ORIENTADO A BALANCE Y ACONDICIONAMIENTO FSICO GENERAL
        carb_lunch = "1 taza de arroz blanco o batata cocida"
        carb_dinner = "1/2 plátano maduro asado o 1 arepa mediana asada"
        if "diabet" in pathology_lower:
            carb_lunch = "1 taza de batata cocida o caraotas negras (bajo índice glucémico)"
            carb_dinner = "1/2 arepa de maíz con afrecho y ensalada verde abundante"

        return {
            "meta_nutricional": "Acondicionamiento Físico & Salud General",
            "desayuno": f"{breakfast_protein}, 1 arepa de maíz asada y café o té sin azúcar.{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, {carb_lunch} y ensalada fresca con aceite vegetal o aguacate.",
            "cena": f"{dinner_protein}{dairy_extra} y {carb_dinner}."
        }"""

new_safe_nut = """    no_oats = any(a in allergies_lower for a in ("avena", "oat", "avena en hojuelas"))
    breakfast_carb_loss = "1 arepa delgada de maíz tostada (50g)" if no_oats else "1 arepa delgada de maíz (50g) o 3 cdas de avena en hojuelas con agua"
    breakfast_carb_hyp = "1 arepa mediana rellena y 1 cambur maduro con infusión natural" if (no_oats or any(a in allergies_lower for a in ("lacteo", "leche"))) else "1 arepa mediana rellena, 1 cambur y café con leche o avena"

    if is_weight_loss:
        # PLAN ORIENTADO A DÉFICIT CALÓRICO Y PÉRDIDA DE GRASA CORPORAL
        return {
            "meta_nutricional": "Déficit Calórico Moderado (Pérdida de Grasa & Masa Corporal)",
            "desayuno": f"{breakfast_protein}, {breakfast_carb_loss} y café o té negro sin azúcar. [Déficit controlado: ~340 kcal, saciante y bajo en azúcares].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1/2 taza de arroz blanco o batata al vapor (porción controlada) y abundante ensalada verde fresca (lechuga, tomate, pepino) con limón y 1 cdta de aceite de oliva o aguacate. [~430 kcal, alto en proteína y fibra].",
            "cena": f"{dinner_protein}{dairy_extra}, ensalada tibia de vegetales al vapor (calabacín, brócoli y zanahoria) con 1/4 de aguacate criollo. Libre de harinas refinadas nocturnas para facilitar la oxidación de grasas. [~290 kcal]."
        }
    elif is_hypertrophy:
        # PLAN ORIENTADO A SUPERÁVIT Y AUMENTO DE MASA MUSCULAR
        return {
            "meta_nutricional": "Superávit Calórico Controlado (Hipertrofia Muscular)",
            "desayuno": f"{breakfast_protein}, {breakfast_carb_hyp}. [Superávit energético: ~540 kcal, 32g proteína].{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, 1.5 tazas de arroz blanco con caraotas negras, tajadas de plátano asado y ensalada fresca con aguacate. [~720 kcal, 48g proteína].",
            "cena": f"{dinner_protein}{dairy_extra}, 1 taza de batata cocida o 1 arepa asada mediana y ensalada verde fresca. [~480 kcal, 36g proteína]."
        }
    else:
        # PLAN ORIENTADO A BALANCE Y ACONDICIONAMIENTO FÍSICO GENERAL
        carb_lunch = "1 taza de arroz blanco o batata cocida"
        carb_dinner = "1/2 plátano maduro asado o 1 arepa mediana asada"
        if "diabet" in pathology_lower:
            carb_lunch = "1 taza de batata cocida o caraotas negras (bajo índice glucémico)"
            carb_dinner = "1/2 arepa de maíz con afrecho y ensalada verde abundante"

        return {
            "meta_nutricional": "Acondicionamiento Físico & Salud General",
            "desayuno": f"{breakfast_protein}, 1 arepa de maíz asada y café o té sin azúcar.{asthma_note}",
            "almuerzo": f"{lunch_protein}{sodium_note}, {carb_lunch} y ensalada fresca con aceite vegetal o aguacate.",
            "cena": f"{dinner_protein}{dairy_extra} y {carb_dinner}."
        }


def _build_daily_variant_nutrition(
    day_name: str,
    day_idx: int,
    allergies: str | list | None = None,
    pathologies: str | list | None = None,
    goal: str | None = None
) -> dict:
    \"\"\"Genera una combinación nutricional única por cada día de la semana (Lunes a Domingo),
    estrictamente adaptada a las alergias del usuario, patologías clínicas y meta metabólica.\"\"\"
    if isinstance(allergies, list):
        all_txt = " ".join([str(a).lower() for a in allergies])
    else:
        all_txt = (allergies or "").lower()

    if isinstance(pathologies, list):
        path_txt = " ".join([str(p).lower() for p in pathologies])
    else:
        path_txt = (pathologies or "").lower()

    goal_txt = (goal or "").lower()
    is_weight_loss = any(k in goal_txt for k in ("bajar", "peso", "grasa", "definici", "corporal", "adelgazar", "tonifi"))
    is_hypertrophy = any(k in goal_txt for k in ("masa", "hipertrofia", "volumen", "aumento", "muscular"))

    no_egg = any(a in all_txt for a in ("huevo", "huevos", "clara", "yema"))
    no_dairy = any(a in all_txt for a in ("lacteo", "lácteo", "leche", "queso", "caseina", "lactosa"))
    no_seafood = any(a in all_txt for a in ("marisco", "mariscos", "camaron", "camarones", "pescado", "atun", "atún", "sardina"))
    no_fish = any(a in all_txt for a in ("pescado", "atun", "atún", "sardina"))
    no_oats = any(a in all_txt for a in ("avena", "oat", "avena en hojuelas"))
    no_gluten = any(a in all_txt for a in ("gluten", "trigo", "pan", "harina de trigo"))

    # Variaciones de Desayuno (7 días)
    if no_egg:
        b_prots = [
            "100g de pechuga de pollo desmechada con sofrito criollo (tomate, cebolla)",
            "1 taza de caraotas negras guisadas con toque de comino y orégano",
            "100g de carne molida magra salteada con pimentón",
            "100g de pollo a la plancha en tiritas con sal marina",
            "1 taza de frijoles rojos criollos con cilantro picadito",
            "100g de carne magra mechada ligera",
            "100g de jamón de pavo o pechuga de pollo desmenuzada"
        ]
    else:
        b_prots = [
            "2 huevos pericos criollos (revueltos con tomate y cebolla)",
            "Tortilla de 2 huevos con espinacas frescas y orégano",
            "2 huevos sancochados con sal marina y pimienta",
            "2 huevos revueltos suaves con cilantro y cebollín",
            "Omelette de 2 huevos relleno de calabacín rallado",
            "2 huevos pochados o a la plancha con gotas de aceite de oliva",
            "Revuelto de 2 huevos con champiñones frescos y tomate"
        ]

    if no_oats:
        b_carbs = [
            "1 arepa pequeña de maíz asada",
            "1/2 plátano verde o maduro hervido",
            "1 taza de batata cocida en rodajas",
            "1 arepa delgada de maíz blanco tostada",
            "1 trozo de yuca hervida con toque de orégano",
            "1 arepa pequeña asada con afrecho o semillas de chía",
            "1/2 taza de puré de auyama / calabaza criolla"
        ]
    else:
        b_carbs = [
            "1 arepa pequeña de maíz blanco asada",
            "3 cucharadas de avena en hojuelas cocida con agua y canela",
            "1/2 plátano maduro asado",
            "1 arepa delgada tostada de maíz",
            "3 cucharadas de avena tibia con agua y semillas",
            "1 taza de batata dulce cocida",
            "1 arepa pequeña asada al budare"
        ]

    b_fats = "1/4 de aguacate criollo en rebanadas" if no_dairy else "30g de queso blanco llanero rallado o 1/4 de aguacate criollo"

    # Variaciones de Almuerzo (7 días)
    if no_seafood:
        l_prots = [
            "150g de pechuga de pollo a la plancha con limón y ajo",
            "150g de carne magra de res (bistec criollo) a la plancha",
            "150g de pollo desmechado guisado con vegetales (pimentón, cebolla, calabacín)",
            "140g de carne molida magra preparada con orégano y laurel",
            "150g de pechuga de pollo al horno con romero y orégano",
            "150g de pulpa negra o solomo magro en tiras salteado",
            "1 taza grande de caraotas negras espesas con pechuga de pollo picadita"
        ]
    else:
        l_prots = [
            "150g de pechuga de pollo a la plancha con limón y cilantro",
            "140g de filete de pescado blanco seguro (merluza o curvina fresca) a la plancha",
            "150g de carne magra de res a la plancha con orégano",
            "130g de atún al natural en agua con cebollín y limón",
            "150g de pechuga de pollo al horno con vegetales",
            "140g de filete de pescado blanco al vapor con limón y sal marina",
            "150g de carne molida magra con sofrito criollo"
        ]

    l_carbs = [
        "1/2 taza de arroz blanco al vapor con caraotas negras",
        "1 taza de batata dulce cocida",
        "1/2 taza de arroz blanco cocido con cilantro",
        "1 trozo mediano de yuca hervida",
        "1/2 taza de arroz con frijoles bayos criollos",
        "1/2 plátano maduro horneado",
        "1 taza de puré de batata o calabaza criolla"
    ] if is_weight_loss else [
        "1 taza de arroz blanco con 1/2 taza de caraotas negras y tajadas al horno",
        "1.5 tazas de batata cocida en rodajas con aceite de oliva",
        "1 taza de arroz blanco con lentejas criollas",
        "1 trozo generoso de yuca hervida con toque de aceite de oliva",
        "1 taza de arroz integral o blanco con caraotas",
        "1 plátano maduro horneado con canela",
        "1 taza de arroz blanco con frijoles y vegetales salteados"
    ]

    l_salads = [
        "ensalada verde fresca (lechuga, tomate, pepino) con limón y 1 cdta de aceite",
        "ensalada de repollo rallado, zanahoria y cilantro con vinagreta natural",
        "ensalada de espinacas baby, tomate manzano y pepino con vinagre",
        "ensalada mixta de lechuga, cebolla morada y rodajas de aguacate",
        "ensalada de vainitas al vapor con tomate picado y limón",
        "ensalada fresca de rúcula, lechuga y pepino crujiente",
        "ensalada rallada de remolacha y zanahoria con gotas de limón"
    ]

    # Variaciones de Cena (7 días)
    if no_seafood:
        if no_egg:
            d_prots = [
                "130g de pechuga de pollo desmechada con cebolla y pimentón",
                "120g de carne magra salteada con calabacín",
                "130g de pollo a la plancha con orégano y ajo",
                "120g de carne molida limpia con cilantro",
                "130g de pollo desmenuzado en caldo ligero de vegetales",
                "120g de bistec magro a la plancha en tiras",
                "1 taza de caraotas negras licuadas como crema espesa"
            ]
        else:
            d_prots = [
                "2 huevos sancochados con sal marina y orégano",
                "130g de pechuga de pollo desmechada con vegetales",
                "Tortilla de 2 claras con espinacas y tomate",
                "120g de carne magra salteada con calabacín",
                "2 huevos revueltos con cilantro y cebollín",
                "130g de pollo a la plancha con limón",
                "Revuelto ligero de claras con champiñones criollos"
            ]
    else:
        if no_egg:
            d_prots = [
                "120g de atún en agua con vegetales salteados",
                "130g de pechuga de pollo a la plancha",
                "120g de filete de pescado blanco al vapor",
                "120g de carne magra salteada con calabacín",
                "120g de atún al natural con limón y cilantro",
                "130g de pollo desmechado con sofrito criollo",
                "120g de sardinas frescas limpias a la plancha"
            ]
        else:
            d_prots = [
                "120g de atún en agua con vegetales salteados",
                "2 huevos sancochados con 1/4 de aguacate",
                "130g de pechuga de pollo a la plancha",
                "Tortilla de 2 claras con vegetales al vapor",
                "120g de pescado blanco seguro a la plancha",
                "2 huevos revueltos suaves con cilantro",
                "120g de atún en agua con tomate y cebolla picadita"
            ]

    d_carbs = [
        "ensalada tibia de vegetales al vapor (calabacín, zanahoria) con aguacate criollo",
        "1 arepa delgada pequeña de maíz asada",
        "1/2 plátano maduro asado con vegetales verdes",
        "crema tibia de auyama / calabaza con semillas",
        "ensalada fresca verde abundante con vinagre y aceite de oliva",
        "1/2 taza de batata cocida en rodajas con orégano",
        "vegetales salteados en sartén (pimentón, cebolla, calabacín)"
    ]

    idx = day_idx % 7
    b_desc = f"{b_prots[idx]}, {b_carbs[idx]} y {b_fats} con café negro o infusión sin azúcar."
    l_desc = f"{l_prots[idx]}, {l_carbs[idx]} y {l_salads[idx]}."
    d_desc = f"{d_prots[idx]} acompañado de {d_carbs[idx]}."

    return {
        "dia": day_name,
        "meta_nutricional": "Déficit Calórico & Definición Muscular" if is_weight_loss else ("Superávit Controlado & Hipertrofia" if is_hypertrophy else "Salud & Rendimiento Funcional"),
        "desayuno": b_desc,
        "almuerzo": l_desc,
        "cena": d_desc
    }"""

assert old_safe_nut in content, "old_safe_nut not found"
content = content.replace(old_safe_nut, new_safe_nut, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: _build_daily_variant_nutrition added and safe nutrition patched!")
