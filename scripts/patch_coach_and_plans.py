import re

path = "backend/app/routers/coach.py"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# 1. Update signature of _normalize_structured_plan
old_sig = """def _normalize_structured_plan(
    raw_plan,
    intensity: str = "Media",
    level: str = "Intermedio",
    requested_focus: str | None = None,
    is_complementary_days: bool = False,
    user_message: str = "",
    is_no_equipment: bool = False,
    has_active_plan: bool = False,
    history: list | None = None,
    affected_zone: str | None = None,
) -> dict | None:"""

new_sig = """def _normalize_structured_plan(
    raw_plan,
    intensity: str = "Media",
    level: str = "Intermedio",
    requested_focus: str | None = None,
    is_complementary_days: bool = False,
    user_message: str = "",
    is_no_equipment: bool = False,
    has_active_plan: bool = False,
    history: list | None = None,
    affected_zone: str | None = None,
    allergies: str | list | None = None,
    pathologies: str | list | None = None,
    goal: str | None = None,
) -> dict | None:"""

assert old_sig in content, "old_sig not found"
content = content.replace(old_sig, new_sig, 1)

# 2. Update nutrition fallback inside _normalize_structured_plan
old_nut = """    nutrition = raw_plan.get("nutrition")
    if isinstance(nutrition, dict):
        nutrition = {str(k): str(v) for k, v in nutrition.items()}
    else:
        nutrition = {}"""

new_nut = """    raw_nut = raw_plan.get("nutrition")
    if isinstance(raw_nut, dict) and raw_nut:
        nutrition = {str(k): str(v) for k, v in raw_nut.items()}
    else:
        nutrition = _build_daily_variant_nutrition("Lunes", 0, allergies, pathologies, goal)"""

assert old_nut in content, "old_nut not found"
content = content.replace(old_nut, new_nut, 1)

# 3. Update days_schedule in target_days loop
old_target_loop = """                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": t_title,
                    "exercises": clean_day_exs,
                }
                active_day_counter += 1
            else:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": True,
                    "title": f"Día de Descanso y Supercompensación Muscular ({d})",
                    "exercises": [],
                    "rest_advice": f"Hoy {d} tus fibras musculares se reparan y sintetizan nuevas proteínas. El descanso neuromuscular de 48-72h optimiza la adaptación.",
                }"""

new_target_loop = """                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": False,
                    "title": t_title,
                    "exercises": clean_day_exs,
                    "nutrition": _build_daily_variant_nutrition(d, active_day_counter, allergies, pathologies, goal),
                }
                active_day_counter += 1
            else:
                days_schedule[d] = {
                    "day_name": d,
                    "is_rest": True,
                    "title": f"Día de Descanso y Supercompensación Muscular ({d})",
                    "exercises": [],
                    "rest_advice": f"Hoy {d} tus fibras musculares se reparan y sintetizan nuevas proteínas. El descanso neuromuscular de 48-72h optimiza la adaptación.",
                    "nutrition": _build_daily_variant_nutrition(d, active_day_counter, allergies, pathologies, goal),
                }"""

assert old_target_loop in content, "old_target_loop not found"
content = content.replace(old_target_loop, new_target_loop, 1)

# 4. Set first day nutrition as primary plan nutrition
old_cycle_dates = "    cycle_dates = _extract_cycle_dates(user_message, has_active_plan=has_active_plan, history=history)"
new_cycle_dates = """    if recommended_days and recommended_days[0] in days_schedule:
        first_day_nut = days_schedule[recommended_days[0]].get("nutrition")
        if first_day_nut:
            nutrition = first_day_nut

    cycle_dates = _extract_cycle_dates(user_message, has_active_plan=has_active_plan, history=history)"""

assert old_cycle_dates in content, "old_cycle_dates not found"
content = content.replace(old_cycle_dates, new_cycle_dates, 1)

# 5. Restructure _get_day_content to check requested focuses FIRST, then affected_zone, then default
old_get_day = """        def _get_day_content(day_idx: int) -> tuple[str, list]:
            if affected_zone == "hombro":
                day_titles = [
                    f"Tren Inferior: Cuádriceps y Estabilidad (Protección Hombros) ({badge_lbl})",
                    f"Tren Inferior: Isquiotibiales y Cadena Posterior ({badge_lbl})",
                    f"Core y Suelo: Abdomen y Estabilidad sin Carga Articular ({badge_lbl})",
                    f"Tren Inferior: Glúteos y Gemelos / Sóleo ({badge_lbl})",
                    f"Tren Inferior y Core: Circuito Funcional Seguro ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:3] + core_front[:1],
                    legs_hams[:3] + core_obliques[:1],
                    core_front[:2] + core_deep[:2],
                    legs_glutes[:2] + legs_unipodal_calves[:2],
                    legs_power_mob[:2] + (legs_hams[3:5] if len(legs_hams) > 4 else legs_hams[:2]),
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )
            elif affected_zone in ("rodilla", "tobillo"):
                day_titles = [
                    f"Tren Superior: Pecho y Tríceps (Cero Impacto Piernas) ({badge_lbl})",
                    f"Tren Superior: Espalda Dorsal y Bíceps ({badge_lbl})",
                    f"Core en Suelo: Abdomen y Estabilidad ({badge_lbl})",
                    f"Tren Superior: Hombros y Torso ({badge_lbl})",
                    f"Torso Completo: Fuerza Controlada sin Apoyo ({badge_lbl})",
                ]
                day_exs_map = [
                    upper_chest_tri[:3] + core_front[:1],
                    upper_back_bi[:3] + core_obliques[:1],
                    core_front[:2] + core_deep[:2],
                    upper_shoulders_post[:3] + core_front[:1],
                    upper_arms_torso[:2] + upper_back_bi[:1] + core_deep[:1],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_tren_superior",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )

            req_parts = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]
            if requested_focus == "cuerpo_completo":"""

new_get_day = """        def _get_day_content(day_idx: int) -> tuple[str, list]:
            req_parts = [p for p in (requested_focus or "").split("_") if p in ("pecho", "espalda", "hombros", "biceps", "triceps", "piernas", "core", "cardio", "femorales")]

            # 1. Prioridad absoluta a focos musculares específicos solicitados por el usuario
            if requested_focus in ("pecho", "pectorales"):
                day_titles = [
                    f"Pecho: Fuerza Pectoral Mayor y Press ({badge_lbl})",
                    f"Pecho: Haz Clavicular e Inclinados ({badge_lbl})",
                    f"Pecho: Aperturas, Cruces y Haz Esternal ({badge_lbl})",
                    f"Pecho: Fondos y Empuje Pectoral Inferior ({badge_lbl})",
                    f"Pecho: Bombeo y Congestión Pectoral ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("pecho", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="pecho",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("espalda", "dorsales"):
                day_titles = [
                    f"Espalda: Dorsal Ancho, Dominadas y Jalones ({badge_lbl})",
                    f"Espalda: Remos Medios y Densidad ({badge_lbl})",
                    f"Espalda: Remos Unilaterales y Trapecio ({badge_lbl})",
                    f"Espalda: Pullover y Cadena Posterior ({badge_lbl})",
                    f"Espalda: Postura Escapular y Romboides ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("espalda", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="espalda",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("hombros",):
                day_titles = [
                    f"Hombros: Deltoides Anterior y Press ({badge_lbl})",
                    f"Hombros: Deltoides Lateral y Elevaciones ({badge_lbl})",
                    f"Hombros: Deltoides Posterior y Escápula ({badge_lbl})",
                    f"Hombros: Pike Push-ups y Fuerza Vertical ({badge_lbl})",
                    f"Hombros: Deltoides 360° y Retracción ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("hombros", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="hombros",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("biceps", "solo_biceps"):
                day_titles = [
                    f"Bíceps: Pico Braquial y Flexión ({badge_lbl})",
                    f"Bíceps: Curl Martillo y Braquial Anterior ({badge_lbl})",
                    f"Bíceps: Tensión Isométrica y Antebrazos ({badge_lbl})",
                    f"Bíceps: Curl Concentrado y Aislamiento ({badge_lbl})",
                    f"Bíceps: Bombeo y Congestión Total ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("biceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="biceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("triceps", "solo_triceps"):
                day_titles = [
                    f"Tríceps: Fondos y Fuerza de Empuje ({badge_lbl})",
                    f"Tríceps: Cabeza Larga y Extensiones ({badge_lbl})",
                    f"Tríceps: Flexiones Diamante y Tensión ({badge_lbl})",
                    f"Tríceps: Extensiones Unilaterales ({badge_lbl})",
                    f"Tríceps: Congestión y Bloqueo Articular ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("triceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="triceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("femorales_isquios", "femorales"):
                day_titles = [
                    f"Isquiotibiales / Femoral: Curl Deslizante y Flexión ({badge_lbl})",
                    f"Isquiotibiales / Femoral: Peso Muerto Rumano ({badge_lbl})",
                    f"Isquiotibiales / Femoral: Buenos Días ({badge_lbl})",
                    f"Isquiotibiales / Femoral: Puentes con Talones Alejados ({badge_lbl})",
                    f"Isquiotibiales / Femoral: Tensión Excéntrica ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("femorales", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="femorales_isquios",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("cuadriceps",):
                day_titles = [
                    f"Cuádriceps: Sentadillas y Fuerza de Extensión ({badge_lbl})",
                    f"Cuádriceps: Búlgaras y Trabajo Unilateral ({badge_lbl})",
                    f"Cuádriceps: Isometría en Pared (Wall Sit) ({badge_lbl})",
                    f"Cuádriceps: Step-ups y Control Excéntrico ({badge_lbl})",
                    f"Cuádriceps: Bombeo y Congestión Vasto Medial ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("cuadriceps", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="cuadriceps",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus in ("gluteos",):
                day_titles = [
                    f"Glúteos: Hip Thrust y Extensión de Cadera ({badge_lbl})",
                    f"Glúteos: Puentes y Patadas en Cuadrupedia ({badge_lbl})",
                    f"Glúteos: Sentadilla Sumo y Aductores ({badge_lbl})",
                    f"Glúteos: Abducciones y Glúteo Medio ({badge_lbl})",
                    f"Glúteos: Tensión y Activación Pélvica ({badge_lbl})",
                ]
                idx = day_idx % len(day_titles)
                diverse_day_exs = _generate_diverse_session("gluteos", int_hint, seed=dynamic_base_seed + day_idx * 17, is_no_equipment=is_no_equipment)[:4]
                return day_titles[idx], _normalize_exercises(
                    diverse_day_exs,
                    intensity=intensity,
                    level=level,
                    requested_focus="gluteos",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            elif requested_focus == "cuerpo_completo":"""

assert old_get_day in content, "old_get_day not found"
content = content.replace(old_get_day, new_get_day, 1)

# 6. Put clinical adaptation right before default_titles in _get_day_content
old_before_default = """                return day_title, _normalize_exercises(
                    diverse_day,
                    intensity=intensity,
                    level=level,
                    requested_focus=requested_focus,
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            else:
                default_titles = [
                    f"Piernas y Glúteos (Cuádriceps y Glúteos) · {badge_lbl}","""

new_before_default = """                return day_title, _normalize_exercises(
                    diverse_day,
                    intensity=intensity,
                    level=level,
                    requested_focus=requested_focus,
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                )

            # 2. Si no hubo foco específico solicitado, adaptación clínica protectora
            elif affected_zone == "hombro":
                day_titles = [
                    f"Tren Inferior: Cuádriceps y Estabilidad (Protección Hombros) ({badge_lbl})",
                    f"Tren Inferior: Isquiotibiales y Cadena Posterior ({badge_lbl})",
                    f"Core y Suelo: Abdomen y Estabilidad sin Carga Articular ({badge_lbl})",
                    f"Tren Inferior: Glúteos y Gemelos / Sóleo ({badge_lbl})",
                    f"Tren Inferior y Core: Circuito Funcional Seguro ({badge_lbl})",
                ]
                day_exs_map = [
                    legs_quads[:3] + core_front[:1],
                    legs_hams[:3] + core_obliques[:1],
                    core_front[:2] + core_deep[:2],
                    legs_glutes[:2] + legs_unipodal_calves[:2],
                    legs_power_mob[:2] + (legs_hams[3:5] if len(legs_hams) > 4 else legs_hams[:2]),
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_piernas",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )
            elif affected_zone in ("rodilla", "tobillo"):
                day_titles = [
                    f"Tren Superior: Pecho y Tríceps (Cero Impacto Piernas) ({badge_lbl})",
                    f"Tren Superior: Espalda Dorsal y Bíceps ({badge_lbl})",
                    f"Core en Suelo: Abdomen y Estabilidad ({badge_lbl})",
                    f"Tren Superior: Hombros y Torso ({badge_lbl})",
                    f"Torso Completo: Fuerza Controlada sin Apoyo ({badge_lbl})",
                ]
                day_exs_map = [
                    upper_chest_tri[:3] + core_front[:1],
                    upper_back_bi[:3] + core_obliques[:1],
                    core_front[:2] + core_deep[:2],
                    upper_shoulders_post[:3] + core_front[:1],
                    upper_arms_torso[:2] + upper_back_bi[:1] + core_deep[:1],
                ]
                idx = day_idx % len(day_titles)
                return day_titles[idx], _normalize_exercises(
                    day_exs_map[idx],
                    intensity=intensity,
                    level=level,
                    requested_focus="solo_tren_superior",
                    is_no_equipment=is_no_equipment,
                    seen_names_global=weekly_seen_names,
                    seen_gifs_global=weekly_seen_gifs,
                    affected_zone=affected_zone,
                )

            else:
                default_titles = [
                    f"Piernas y Glúteos (Cuádriceps y Glúteos) · {badge_lbl}","""

assert old_before_default in content, "old_before_default not found"
content = content.replace(old_before_default, new_before_default, 1)

# 7. Update call sites of _normalize_structured_plan
old_call_1 = """    structured_plan = _normalize_structured_plan(
        data.get("structured_plan"),
        intensity=effective_intensity,
        level=effective_level,
        requested_focus=requested_focus,
        is_complementary_days=is_complementary,
        user_message=payload.message or "",
        is_no_equipment=is_no_equipment,
        has_active_plan=has_active_plan,
        history=payload.history,
        affected_zone=affected_zone,
    )"""

new_call_1 = """    structured_plan = _normalize_structured_plan(
        data.get("structured_plan"),
        intensity=effective_intensity,
        level=effective_level,
        requested_focus=requested_focus,
        is_complementary_days=is_complementary,
        user_message=payload.message or "",
        is_no_equipment=is_no_equipment,
        has_active_plan=has_active_plan,
        history=payload.history,
        affected_zone=affected_zone,
        allergies=payload.allergies,
        pathologies=payload.pathology_or_allergies,
        goal=payload.user_goal,
    )"""

assert old_call_1 in content, "old_call_1 not found"
content = content.replace(old_call_1, new_call_1, 1)

old_call_2 = """                norm_plan = _normalize_structured_plan(
                    raw_struct,
                    intensity=eff_int,
                    level=eff_lvl,
                    requested_focus=focus_req,
                    user_message=payload.message or "",
                    is_no_equipment=is_no_eq,
                    affected_zone=rescue_zone,
                )"""

new_call_2 = """                norm_plan = _normalize_structured_plan(
                    raw_struct,
                    intensity=eff_int,
                    level=eff_lvl,
                    requested_focus=focus_req,
                    user_message=payload.message or "",
                    is_no_equipment=is_no_eq,
                    affected_zone=rescue_zone,
                    allergies=payload.allergies,
                    pathologies=payload.pathology_or_allergies,
                    goal=payload.user_goal,
                )"""

assert old_call_2 in content, "old_call_2 not found"
content = content.replace(old_call_2, new_call_2, 1)

# 8. Add injury recovery detection in chat_with_coach
old_pain_sync = """    # Sincronización clínica inmediata en PostgreSQL: Si el usuario reporta dolor o molestia en mensaje o estado actual:
    u_reports_pain = any(p in user_msg_lower for p in (
        "duele", "duelen", "dolor", "dolores", "molest", "lesion", "lesión", "lastim", "afectad", "esguince", "inflamad", "al perfil", "añadelo", "anadelo", "agregalo"
    )) or is_submission
    if affected_zone and affected_profile and u_reports_pain:
        _db_sync_user_injury(
            cedula=payload.cedula,
            user_id=payload.user_id,
            injury_label=affected_profile.get('label', affected_zone),
            is_active=True,
            replace_previous=True
        )"""

new_pain_sync = """    # Sincronización clínica inmediata en PostgreSQL: Detección bidireccional (dolor vs recuperación):
    u_reports_recovery = any(p in user_msg_lower for p in (
        "ya no me duele", "ya se me quito", "ya se me quitó", "ya no siento dolor",
        "ya no tengo molestia", "estoy recuperado", "ya estoy bien", "sin dolor",
        "quitalo del perfil", "quítalo del perfil", "borra la lesion", "borra la lesión",
        "quitar lesion", "quitar lesión", "ya paso el dolor", "ya pasó el dolor", "recuperad"
    ))
    if u_reports_recovery:
        _db_sync_user_injury(
            cedula=payload.cedula,
            user_id=payload.user_id,
            injury_label=None,
            is_active=False,
            replace_previous=True
        )
        affected_zone = None
        affected_profile = None

    u_reports_pain = any(p in user_msg_lower for p in (
        "duele", "duelen", "dolor", "dolores", "molest", "lesion", "lesión", "lastim", "afectad", "esguince", "inflamad", "al perfil", "añadelo", "anadelo", "agregalo"
    )) or is_submission
    if affected_zone and affected_profile and u_reports_pain and not u_reports_recovery:
        _db_sync_user_injury(
            cedula=payload.cedula,
            user_id=payload.user_id,
            injury_label=affected_profile.get('label', affected_zone),
            is_active=True,
            replace_previous=True
        )"""

assert old_pain_sync in content, "old_pain_sync not found"
content = content.replace(old_pain_sync, new_pain_sync, 1)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)

print("SUCCESS: coach.py patched cleanly!")
