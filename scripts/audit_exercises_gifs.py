import sys
import os
sys.path.insert(0, os.path.abspath("."))
from backend.app.routers.exercises import get_exercise_gif

test_cases = [
    # Pecho
    ('Flexiones en suelo con rodillas apoyadas (Básico)', 'pecho'),
    ('Flexiones de pecho estándar en suelo (Push-ups) (Intermedio)', 'pecho'),
    ('Flexiones declinadas con pies en cama o sofá (Intermedio)', 'pecho'),
    ('Fondos para pectoral inferior en silla o paralelas (Intermedio)', 'pecho'),
    ('Flexiones con agarre ancho en suelo (Intermedio)', 'pecho'),
    ('Flexiones con agarre ancho y pecho al suelo (Intermedio)', 'pecho'),
    ('Aperturas con mancuernas en banco plano', 'pecho'),
    ('Press de banca plano con barra', 'pecho'),
    ('Flexiones inclinadas con manos en pared o mesa alta (Básico)', 'pecho'),
    ('Empujes isométricos de palmas frente al pecho (Prayer Press) (Básico)', 'pecho'),
    ('Flexiones con manos sobre toallas para aperturas excéntricas', 'pecho'),
    ('Flexiones a una mano asistidas con brazo lateral (Avanzado)', 'pecho'),
    ('Flexiones con déficit profundo sobre libros gruesos o bloques (Avanzado)', 'pecho'),
    
    # Hombros
    ('Press militar con mancuernas sentado', 'hombros'),
    ('Elevaciones laterales con mancuernas', 'hombros'),
    ('Pike push-ups en suelo (Hombros)', 'hombros'),
    ('Pájaros posteriores con mancuernas', 'hombros'),
    ('Elevaciones frontales con botellas o mancuernas', 'hombros'),

    # Espalda
    ('Dominadas pronas en barra', 'espalda'),
    ('Remo con mancuerna a una mano', 'espalda'),
    ('Remo invertido bajo mesa (Inverted Row)', 'espalda'),
    ('Jalón al pecho en polea alta', 'espalda'),
    ('Remo con toalla isométrica en puerta', 'espalda'),

    # Piernas
    ('Sentadilla libre profunda con peso corporal (Intermedio)', 'piernas'),
    ('Sentadilla búlgara con pie en silla o cama (Intermedio)', 'piernas'),
    ('Puente de glúteos en suelo con pausa isométrica', 'piernas'),
    ('Curl femoral deslizante con toalla en suelo', 'piernas'),
    ('Elevación de talones de pie en escalón para pantorrillas', 'piernas'),

    # Tríceps
    ('Fondos de tríceps en silla o banco (Chair Dips)', 'triceps'),
    ('Extensiones de tríceps copa a dos manos', 'triceps'),
    ('Patada de tríceps con mancuerna', 'triceps'),

    # Bíceps
    ('Curl de bíceps con mancuernas supino', 'biceps'),
    ('Curl martillo con botellas o mancuernas', 'biceps'),

    # Core / Abdomen
    ('Crunch abdominal corto controlado en suelo', 'core'),
    ('Plancha frontal isométrica en antebrazos', 'core'),
    ('Plancha lateral isométrica', 'core'),
    ('Mountain Climbers lentos con control de cadera', 'core'),
]

errors = 0
for name, expected_group in test_cases:
    details = get_exercise_gif(name, intensity='media')
    gif = details.get('gif_url', '')
    primary = details.get('primary_muscle', '')
    folder = gif.split('/')[-2] if '/' in gif else 'NONE'
    filename = gif.split('/')[-1] if '/' in gif else ''
    
    # Check if folder matches expected_group
    mismatch = False
    if expected_group == 'pecho' and folder != 'pectorals':
        mismatch = True
    elif expected_group == 'hombros' and folder not in ('delts', 'shoulders'):
        mismatch = True
    elif expected_group == 'espalda' and folder not in ('lats', 'upper-back', 'back', 'traps', 'spine'):
        mismatch = True
    elif expected_group == 'piernas' and folder not in ('quads', 'glutes', 'hamstrings', 'calves', 'abductors', 'adductors'):
        mismatch = True
    elif expected_group == 'triceps' and folder != 'triceps':
        mismatch = True
    elif expected_group == 'biceps' and folder not in ('biceps', 'forearms'):
        mismatch = True
    elif expected_group == 'core' and folder not in ('abs', 'cardio'):
        mismatch = True
        
    tag = "FAIL" if mismatch else "OK"
    if mismatch:
        errors += 1
    print(f"[{tag}] [{expected_group.upper()}] {name[:45]:<45} -> Folder: {folder} | File: {filename}")

print(f"\nTotal Errors: {errors}")
