import sys

# Test the exact rules from resolveGuaranteedGifUrl in anatomy_exercise.dart
def resolveGuaranteedGifUrl(name, agonist, intensityLevel, existingUrl):
    _kGifBase = 'https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/'
    nameLower = name.lower()
    intLower = intensityLevel.lower()
    isLow = 'baja' in intLower or 'basico' in intLower or 'básico' in intLower
    isHigh = 'alta' in intLower or 'avanzado' in intLower

    cleanExisting = (existingUrl or '').strip()
    hasMismatch = (
        'incline-push-up' in cleanExisting or
        'inverted-row-bent-knees' in cleanExisting or
        'inverted-row.gif' in cleanExisting
    )

    # Line 136: Sentadilla Isométrica en Pared (Wall Sit)
    if (('wall sit' in nameLower or 'sentadilla en pared' in nameLower or 'sentadilla isometrica en pared' in nameLower)
        and 'flexion' not in nameLower and 'push' not in nameLower):
        return 'LINE 136: ' + _kGifBase + 'glutes/march-sit-wall.gif'

    # Line 317: Elevación de Talones / Gemelos
    if any(k in nameLower for k in ('talon', 'talón', 'gemelo', 'pantorrilla', 'calf', 'soleo', 'sóleo')):
        # Check exceptions:
        exceptions = ('deslizamiento', 'isquio', 'femoral', 'remo', 'row', 'invertido', 'mesa', 'espalda', 'dorsal', 'toalla')
        if not any(e in nameLower for e in exceptions):
            return 'LINE 345: CALF RAISE!'

    # Line 360: Flexiones de Pecho (Push-ups)
    if any(k in nameLower for k in ('flexion de pecho', 'flexión de pecho', 'flexiones', 'push up', 'pushup', 'lagartija')):
        if 'rodilla' in nameLower or 'apoyadas' in nameLower or isLow:
            return 'LINE 362: ' + _kGifBase + 'pectorals/kneeling-push-up-male.gif'
        if 'inclinad' in nameLower or 'pared' in nameLower or 'mesa' in nameLower:
            return 'LINE 365: ' + _kGifBase + 'pectorals/kneeling-push-up-male.gif'
        if 'declinad' in nameLower:
            return 'LINE 368: ' + _kGifBase + 'pectorals/decline-push-up.gif'
        return 'LINE 370: ' + _kGifBase + ('pectorals/barbell-bench-press.gif' if isHigh else 'pectorals/push-up.gif')

    return 'NO MATCH'

print("Test 1:", resolveGuaranteedGifUrl("Flexiones inclinadas con manos en pared o mesa alta (Básico)", "Pectorales", "Avanzado (Intensidad Alta)", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/pectorals/incline-push-up.gif"))
print("Test 2:", resolveGuaranteedGifUrl("Remo invertido bajo mesa firme con talones en suelo", "Dorsal Ancho, Espalda Media", "Avanzado (Intensidad Alta)", "https://raw.githubusercontent.com/JahelCuadrado/ExerciseGymGifsDB/main/upper-back/inverted-row.gif"))
